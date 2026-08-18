from typing import Optional

from tavily import TavilyClient


TAVILY_API_KEY = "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"


def search_web(query: str) -> Optional[str]:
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