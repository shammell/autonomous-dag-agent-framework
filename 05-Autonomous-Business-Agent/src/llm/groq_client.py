import asyncio
import json
from typing import List, Dict


class GroqClient:
    """Groq API client with exponential backoff + mock mode."""

    def __init__(self, api_key: str, model: str = "llama-3.3-70b-versatile", mock_mode: bool = False):
        self.api_key = api_key
        self.model = model
        self.mock_mode = mock_mode
        self.max_retries = 3
        self.base_delay = 1.0

    async def generate_json(self, messages: List[Dict]) -> str:
        """Generate LLM response with retry logic."""
        if self.mock_mode:
            return self._generate_mock_response(messages)
        return await self._call_groq_api(messages)

    def _generate_mock_response(self, messages: List[Dict]) -> str:
        """Mock response for testing (task-aware)."""
        # Find task description from user message
        task_desc = ""
        for m in messages:
            if m.get("role") == "user" and "Task:" in m.get("content", ""):
                task_desc = m["content"].split("Task:")[1].split("\n")[0].strip()
                break

        # Count tool calls in THIS conversation (after system prompt)
        assistant_messages = sum(1 for m in messages if m.get("role") == "assistant")

        # Task-specific responses
        if assistant_messages >= 1:
            # After 1 tool call, provide unique final answer per task
            if "market trends" in task_desc:
                answer = "AI startup market shows 15% YoY growth with strong venture funding momentum."
            elif "financial projection" in task_desc:
                answer = "AI SaaS financial models project 25% CAGR with improving unit economics."
            elif "competitor pricing" in task_desc or "pricing model" in task_desc:
                answer = "Competitor pricing ranges from $99-$999/month with value-based differentiation."
            else:
                answer = f"Analysis of '{task_desc}' complete."

            return json.dumps({
                "thought": "Analysis complete. Providing final answer.",
                "tool": "FinalAnswer",
                "tool_input": {"answer": answer}
            })
        else:
            # First call: search tool
            return json.dumps({
                "thought": f"Analyzing: {task_desc}",
                "tool": "MarketSearchTool",
                "tool_input": {"query": task_desc}
            })

    async def _call_groq_api(self, messages: List[Dict]) -> str:
        """Call Groq API with retry logic."""
        for attempt in range(self.max_retries):
            try:
                from groq import Groq

                client = Groq(api_key=self.api_key)
                response = client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=0.1,
                    max_tokens=500,
                    response_format={"type": "json_object"}
                )

                return response.choices[0].message.content

            except Exception as e:
                if attempt < self.max_retries - 1:
                    delay = self.base_delay * (2 ** attempt)
                    await asyncio.sleep(delay)
                else:
                    raise RuntimeError(f"Groq API failed after {self.max_retries} attempts: {e}")
