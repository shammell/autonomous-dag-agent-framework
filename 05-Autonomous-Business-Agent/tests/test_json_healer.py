import pytest
from src.execution.json_healer import JSONHealer
from src.models.react_state import ReActState


@pytest.fixture
def healer():
    return JSONHealer()


@pytest.fixture
def state():
    return ReActState(step_index=0, phase="THOUGHT")


def test_valid_json(healer, state):
    """Valid JSON parses directly."""
    raw = '{"thought": "test", "tool": "MarketSearchTool", "tool_input": {}}'
    result = healer.parse(raw, state)
    assert result is not None
    assert result["thought"] == "test"
    assert result["tool"] == "MarketSearchTool"
    assert state.json_parse_error is None


def test_markdown_wrapped_json(healer, state):
    """Extract JSON from markdown code blocks."""
    raw = '```json\n{"thought": "test", "tool": "FinancialAnalyzer"}\n```'
    result = healer.parse(raw, state)
    assert result is not None
    assert result["tool"] == "FinancialAnalyzer"


def test_trailing_comma(healer, state):
    """Fix trailing commas."""
    raw = '{"thought": "test", "tool": "MarketSearchTool",}'
    result = healer.parse(raw, state)
    assert result is not None
    assert result["thought"] == "test"


def test_unquoted_keys(healer, state):
    """Fix unquoted keys."""
    raw = '{thought: "test", tool: "FinancialAnalyzer"}'
    result = healer.parse(raw, state)
    assert result is not None
    assert result["thought"] == "test"


def test_with_comments(healer, state):
    """Remove comments."""
    raw = '''// Comment here
{"thought": "test", "tool": "MarketSearchTool"}'''
    result = healer.parse(raw, state)
    assert result is not None
    assert result["tool"] == "MarketSearchTool"


def test_complete_malformed(healer, state):
    """Malformed JSON returns None + error."""
    raw = 'not json at all {{{]]]'
    result = healer.parse(raw, state)
    assert result is None
    assert state.json_parse_error is not None
    assert "All healing strategies failed" in state.json_parse_error
