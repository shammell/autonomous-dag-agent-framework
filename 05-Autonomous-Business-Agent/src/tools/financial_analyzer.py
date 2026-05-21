from .base import BaseTool


class FinancialAnalyzer(BaseTool):
    """Sandboxed numeric expression evaluator."""

    ALLOWED_NAMES = {
        "abs": abs,
        "round": round,
        "min": min,
        "max": max,
        "sum": sum,
        "pow": pow,
    }

    def __init__(self):
        super().__init__(
            name="FinancialAnalyzer",
            description="Evaluate financial calculations safely"
        )

    async def execute(self, input_data: dict) -> str:
        """Evaluate numeric expression in sandbox."""
        expression = input_data.get("expression", "")
        if not expression:
            raise ValueError("Expression cannot be empty")

        try:
            result = eval(
                expression,
                {"__builtins__": {}},
                self.ALLOWED_NAMES
            )
            return f"Result: {result}"
        except Exception as e:
            raise ValueError(f"Evaluation error: {str(e)}")
