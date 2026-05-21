from abc import ABC, abstractmethod


class BaseTool(ABC):
    """Abstract tool interface."""

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description

    @abstractmethod
    async def execute(self, input_data: dict) -> str:
        """Execute tool and return string result."""
        pass
