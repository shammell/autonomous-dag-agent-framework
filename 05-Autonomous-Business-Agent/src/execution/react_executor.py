import asyncio
import time
from datetime import datetime
from typing import Dict, Optional
from ..models.react_state import ReActState, ToolResult
from ..models.task import Task
from ..llm.groq_client import GroqClient
from ..execution.json_healer import JSONHealer
from ..execution.context_manager import ContextManager
from ..telemetry.execution_auditor import ExecutionAuditor
from ..tools.base import BaseTool


class ReActExecutor:
    """State machine for ReAct loop execution."""

    MAX_STEPS = 3
    TIMEOUT_SECONDS = 60

    def __init__(
        self,
        groq_client: GroqClient,
        tools: Dict[str, BaseTool],
        auditor: ExecutionAuditor,
        context_manager: ContextManager,
    ):
        self.groq = groq_client
        self.tools = tools
        self.auditor = auditor
        self.context_mgr = context_manager
        self.json_healer = JSONHealer()

    async def execute_task(self, task: Task) -> Task:
        """Execute single task via ReAct loop (isolated state per task)."""
        state = ReActState(step_index=0, phase="THOUGHT")
        # CRITICAL: Fresh conversation history per task - NO state contamination
        conversation_history = [
            {
                "role": "system",
                "content": self._build_system_prompt()
            }
        ]

        try:
            async with asyncio.timeout(self.TIMEOUT_SECONDS):
                for step in range(self.MAX_STEPS):
                    state.step_index = step
                    state.timestamp = datetime.utcnow()

                    # PHASE 1: Generate Thought + Tool Decision
                    state.phase = "THOUGHT"
                    llm_response = await self._call_llm(task, conversation_history, state)

                    # PHASE 2: Parse JSON (with self-healing)
                    parsed = self.json_healer.parse(llm_response, state)
                    if not parsed:
                        # Feed error back as observation
                        observation = f"JSON Parse Error: {state.json_parse_error}. Please output valid JSON."
                        conversation_history.append({
                            "role": "system",
                            "content": f"[OBSERVATION] {observation}"
                        })
                        await self.auditor.log_step(task.task_id, state)
                        continue

                    state.thought = parsed.get("thought")
                    state.tool_name = parsed.get("tool")
                    state.tool_input = parsed.get("tool_input", {})

                    # PHASE 3: Tool Execution or Final Answer
                    if state.tool_name == "FinalAnswer":
                        state.phase = "FINAL_ANSWER"
                        state.final_answer = state.tool_input.get("answer")
                        task.status = "COMPLETED"
                        task.result = {"answer": state.final_answer}
                        await self.auditor.log_step(task.task_id, state)
                        break

                    state.phase = "TOOL_CALL"
                    tool_result = await self._execute_tool(state.tool_name, state.tool_input)

                    # PHASE 4: Observation
                    state.phase = "OBSERVATION"
                    if tool_result.status == "success":
                        state.observation = tool_result.output
                    else:
                        state.observation = f"Tool Error: {tool_result.error_message}"

                    conversation_history.append({
                        "role": "assistant",
                        "content": llm_response
                    })
                    conversation_history.append({
                        "role": "system",
                        "content": f"[OBSERVATION] {state.observation}"
                    })

                    # Context pruning
                    if self.context_mgr.should_prune(conversation_history):
                        old_len = len(str(conversation_history))
                        conversation_history = self.context_mgr.prune(conversation_history)
                        new_len = len(str(conversation_history))
                        state.context_pruned = True
                        state.context_tokens_estimate = new_len // 4

                    await self.auditor.log_step(task.task_id, state)

                if task.status != "COMPLETED":
                    task.status = "FAILED"
                    task.error_message = f"Max steps ({self.MAX_STEPS}) exceeded"

        except asyncio.TimeoutError:
            task.status = "FAILED"
            task.error_message = f"Timeout after {self.TIMEOUT_SECONDS}s"
        except Exception as e:
            task.status = "FAILED"
            task.error_message = str(e)

        return task

    async def _call_llm(self, task: Task, history: list, state: ReActState) -> str:
        """Call Groq LLM with ReAct prompt (task-specific context)."""
        user_message = f"Task: {task.description}\n\nAvailable tools: {list(self.tools.keys())}"

        # history already has system prompt - just append user message
        messages = history + [{"role": "user", "content": user_message}]

        response = await self.groq.generate_json(messages)
        return response

    def _build_system_prompt(self) -> str:
        """ReAct system prompt with strict JSON schema."""
        return """You are a business analysis agent. Use the following ReAct format:

Output ONLY valid JSON:
{
  "thought": "Your reasoning about the current step",
  "tool": "tool_name or 'FinalAnswer'",
  "tool_input": {"key": "value"}
}

Tools available:
- MarketSearchTool: Search market information (input: {"query": "search term"})
- FinancialAnalyzer: Analyze financial data (input: {"expression": "math expression"})
- FinalAnswer: MUST use this when task is complete (input: {"answer": "final result"})

CRITICAL: After AT MOST 1 tool call, return FinalAnswer immediately.
Do NOT make multiple tool calls. Summarize findings in FinalAnswer.
Your response MUST have "tool": "FinalAnswer" within 2 turns."""

    async def _execute_tool(self, tool_name: str, tool_input: dict) -> ToolResult:
        """Execute tool with error handling."""
        start = time.time()

        if tool_name not in self.tools:
            return ToolResult(
                tool_name=tool_name,
                status="error",
                error_message=f"Tool '{tool_name}' not found",
                execution_time_ms=(time.time() - start) * 1000
            )

        try:
            tool = self.tools[tool_name]
            output = await tool.execute(tool_input)
            return ToolResult(
                tool_name=tool_name,
                status="success",
                output=output,
                execution_time_ms=(time.time() - start) * 1000
            )
        except Exception as e:
            return ToolResult(
                tool_name=tool_name,
                status="error",
                error_message=str(e),
                execution_time_ms=(time.time() - start) * 1000
            )
