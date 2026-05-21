from typing import List, Dict


class ContextManager:
    """Rolling window context pruning."""

    MAX_CONTEXT_CHARS = 12000  # ~3000 tokens for Llama-3-8b
    PRUNE_TO_CHARS = 8000      # Keep last 2000 tokens

    def should_prune(self, conversation: List[Dict]) -> bool:
        """Check if context exceeds threshold."""
        total_chars = sum(len(msg.get("content", "")) for msg in conversation)
        return total_chars > self.MAX_CONTEXT_CHARS

    def prune(self, conversation: List[Dict]) -> List[Dict]:
        """Keep system prompt + recent messages."""
        if not conversation:
            return conversation

        # Always keep first message (system prompt)
        system_prompt = [conversation[0]]

        # Keep most recent messages until within budget
        recent = []
        chars_accumulated = 0

        for msg in reversed(conversation[1:]):
            msg_len = len(msg.get("content", ""))
            if chars_accumulated + msg_len > self.PRUNE_TO_CHARS:
                break
            recent.insert(0, msg)
            chars_accumulated += msg_len

        return system_prompt + recent
