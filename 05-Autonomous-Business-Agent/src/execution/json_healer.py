import json
import re
from typing import Optional, Dict
from ..models.react_state import ReActState


class JSONHealer:
    """Self-healing JSON parser for malformed LLM output."""

    def parse(self, raw_response: str, state: ReActState) -> Optional[Dict]:
        """Attempt to parse JSON with progressive fallback strategies."""
        state.json_parse_error = None

        # Strategy 1: Direct parse
        try:
            return json.loads(raw_response)
        except json.JSONDecodeError as e:
            state.json_parse_error = str(e)

        # Strategy 2: Extract JSON from markdown code blocks
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', raw_response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass

        # Strategy 3: Find first complete JSON object
        json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', raw_response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(0))
            except json.JSONDecodeError:
                pass

        # Strategy 4: Fix common errors (trailing commas, unquoted keys)
        cleaned = self._fix_common_errors(raw_response)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            state.json_parse_error = f"All healing strategies failed. Final error: {e}"
            state.recovery_attempt += 1
            return None

    def _fix_common_errors(self, text: str) -> str:
        """Fix common JSON syntax errors."""
        # Remove trailing commas before } or ]
        text = re.sub(r',\s*([}\]])', r'\1', text)

        # Fix unquoted keys (simple heuristic)
        text = re.sub(r'(\w+):', r'"\1":', text)

        # Remove comments
        text = re.sub(r'//.*?\n', '\n', text)
        text = re.sub(r'/\*.*?\*/', '', text, flags=re.DOTALL)

        return text
