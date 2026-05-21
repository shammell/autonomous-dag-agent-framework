import pytest
import asyncio
from src.tools.market_search import MarketSearchTool
from src.tools.financial_analyzer import FinancialAnalyzer


@pytest.mark.asyncio
async def test_market_search_mock():
    """MarketSearchTool mock mode."""
    tool = MarketSearchTool(use_real_search=False)
    result = await tool.execute({"query": "AI startups"})
    assert "Market analysis" in result
    assert "AI startups" in result


@pytest.mark.asyncio
async def test_market_search_empty_query():
    """Empty query raises error."""
    tool = MarketSearchTool(use_real_search=False)
    with pytest.raises(ValueError, match="Query cannot be empty"):
        await tool.execute({"query": ""})


@pytest.mark.asyncio
async def test_financial_analyzer_simple():
    """FinancialAnalyzer safe eval."""
    tool = FinancialAnalyzer()
    result = await tool.execute({"expression": "2 + 2 * 3"})
    assert "Result: 8" in result


@pytest.mark.asyncio
async def test_financial_analyzer_functions():
    """FinancialAnalyzer with allowed functions."""
    tool = FinancialAnalyzer()
    result = await tool.execute({"expression": "max(5, 10)"})
    assert "Result: 10" in result


@pytest.mark.asyncio
async def test_financial_analyzer_injection():
    """FinancialAnalyzer blocks injection."""
    tool = FinancialAnalyzer()
    with pytest.raises(ValueError, match="Evaluation error"):
        await tool.execute({"expression": "__import__('os').system('ls')"})
