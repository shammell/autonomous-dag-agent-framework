import pytest
from src.execution.context_manager import ContextManager


@pytest.fixture
def mgr():
    return ContextManager()


def test_no_pruning_needed(mgr):
    """Context under threshold."""
    msgs = [
        {"role": "system", "content": "System prompt"},
        {"role": "user", "content": "x" * 1000},
    ]
    assert not mgr.should_prune(msgs)


def test_pruning_triggered(mgr):
    """Context exceeds threshold."""
    msgs = [
        {"role": "system", "content": "x" * 5000},
        {"role": "user", "content": "x" * 5000},
        {"role": "assistant", "content": "x" * 5000},
    ]
    assert mgr.should_prune(msgs)


def test_system_prompt_preserved(mgr):
    """First message (system prompt) always kept."""
    system = {"role": "system", "content": "System prompt"}
    msgs = [system] + [{"role": "user", "content": "x" * 3000} for _ in range(10)]

    pruned = mgr.prune(msgs)
    assert pruned[0] == system


def test_compression_ratio(mgr):
    """Calculate compression ratio."""
    msgs = [
        {"role": "system", "content": "x" * 5000},
        {"role": "user", "content": "x" * 5000},
        {"role": "assistant", "content": "x" * 5000},
    ]

    pruned = mgr.prune(msgs)
    old_size = sum(len(m.get("content", "")) for m in msgs)
    new_size = sum(len(m.get("content", "")) for m in pruned)

    assert old_size > new_size
    assert len(pruned) < len(msgs)


def test_empty_conversation(mgr):
    """Empty conversation handled."""
    pruned = mgr.prune([])
    assert pruned == []
