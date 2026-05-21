import pytest
import asyncio
from src.execution.react_executor import ReActExecutor
from src.execution.context_manager import ContextManager
from src.llm.groq_client import GroqClient
from src.telemetry.execution_auditor import ExecutionAuditor
from src.tools.market_search import MarketSearchTool
from src.tools.financial_analyzer import FinancialAnalyzer
from src.models.task import Task


@pytest.fixture
def executor():
    groq = GroqClient("mock-key", mock_mode=True)
    tools = {
        "MarketSearchTool": MarketSearchTool(use_real_search=False),
        "FinancialAnalyzer": FinancialAnalyzer(),
    }
    auditor = ExecutionAuditor("logs")
    context_mgr = ContextManager()
    return ReActExecutor(groq, tools, auditor, context_mgr)


@pytest.mark.asyncio
async def test_happy_path(executor):
    """Task completes successfully."""
    task = Task(description="Calculate 10 + 20")

    # Mock LLM to return FinalAnswer immediately
    original_call = executor._call_llm

    async def mock_llm(*args, **kwargs):
        return '{"thought": "Simple calculation", "tool": "FinalAnswer", "tool_input": {"answer": "30"}}'

    executor._call_llm = mock_llm

    result = await executor.execute_task(task)

    assert result.status == "COMPLETED"
    assert result.result is not None
    assert result.result["answer"] == "30"


@pytest.mark.asyncio
async def test_malformed_json_recovery(executor):
    """Recovers from malformed JSON."""
    task = Task(description="Test malformed JSON recovery")

    call_count = 0

    async def mock_llm(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return 'invalid json {{{]'
        return '{"thought": "Recovered", "tool": "FinalAnswer", "tool_input": {"answer": "success"}}'

    executor._call_llm = mock_llm

    result = await executor.execute_task(task)

    assert result.status == "COMPLETED"
    assert call_count == 2


@pytest.mark.asyncio
async def test_tool_error_handling(executor):
    """Tool error handled gracefully."""
    task = Task(description="Test tool error")

    call_count = 0

    async def mock_llm(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return '{"thought": "Will fail", "tool": "UnknownTool", "tool_input": {}}'
        return '{"thought": "Retry", "tool": "FinalAnswer", "tool_input": {"answer": "recovered"}}'

    executor._call_llm = mock_llm

    result = await executor.execute_task(task)

    assert result.status == "COMPLETED"
    assert call_count == 2


@pytest.mark.asyncio
async def test_max_steps_exceeded(executor):
    """Task fails after max steps."""
    task = Task(description="Infinite loop test")

    async def mock_llm(*args, **kwargs):
        return '{"thought": "Loop", "tool": "MarketSearchTool", "tool_input": {"query": "test"}}'

    executor._call_llm = mock_llm

    result = await executor.execute_task(task)

    assert result.status == "FAILED"
    assert "Max steps" in result.error_message
