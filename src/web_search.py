from typing import Optional

from tavily import TavilyClient
from config import TAVILY_API_KEY


def search_web(query: str) -> Optional[str]:
    if not TAVILY_API_KEY:
        return None

    try:
        client = TavilyClient(api_key=TAVILY_API_KEY)

        response = client.search(
            query=query,
            search_depth="ultra-fast",
            max_results=3,
            include_answer=True,
        )

        parts = []

        answer = response.get("answer")
        if answer:
            parts.append(f"Search answer: {answer}")

        for result in response.get("results", []):
            title = result.get("title", "")
            content = result.get("content", "")
            url = result.get("url", "")

            if title and content:
                parts.append(f"Source: {title}. {content} ({url})")

        return "\n".join(parts) if parts else None

    except Exception as error:
        print(f"NIX web search error: {error}")
        return None
