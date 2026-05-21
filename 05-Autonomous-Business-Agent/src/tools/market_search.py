import asyncio
from .base import BaseTool


class MarketSearchTool(BaseTool):
    """Async DuckDuckGo search (mock + real)."""

    def __init__(self, use_real_search: bool = False):
        super().__init__(
            name="MarketSearchTool",
            description="Search market information and business intelligence"
        )
        self.use_real_search = use_real_search
        self.ddgs = None
        if use_real_search:
            try:
                from duckduckgo_search import DDGS
                self.ddgs = DDGS()
            except ImportError:
                pass

    async def execute(self, input_data: dict) -> str:
        """Execute search query."""
        query = input_data.get("query", "")
        if not query:
            raise ValueError("Query cannot be empty")

        if self.use_real_search and self.ddgs:
            return await self._real_search(query)
        return self._mock_search(query)

    async def _real_search(self, query: str) -> str:
        """Real DuckDuckGo search."""
        loop = asyncio.get_event_loop()
        try:
            results = await loop.run_in_executor(None, self._search_sync, query)
            return "\n".join(results[:3])
        except Exception as e:
            return f"Search error: {str(e)}"

    def _search_sync(self, query: str) -> list:
        """Blocking search."""
        try:
            results = self.ddgs.text(query, max_results=3)
            return [f"{r['title']}: {r['body']}" for r in results]
        except Exception:
            return []

    def _mock_search(self, query: str) -> str:
        """Mock search results."""
        results = [
            f"Market analysis for '{query}': Current trends show positive outlook.",
            f"Financial data for '{query}': Revenue growth of 15% YoY.",
            f"Competitor landscape for '{query}': 3 major players identified.",
        ]
        return "\n".join(results)
