from typing import Optional

from groq import Groq
from web_search import search_web


MODEL_NAME = "llama-3.1-8b-instant"

GROQ_API_KEY = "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"


def ask_online_ai(message: str) -> Optional[str]:
    try:
        web_context = search_web(message)

        system_prompt = (
            "You are NIX, a fast and helpful Linux voice assistant. "
            "Answer clearly in natural English. "
            "Answer in one or two short sentences unless asked for detail."
            
        )

        if web_context:
            system_prompt += (
                "\nUse this current web-search context to answer accurately. "
                "If it does not answer the question, say so.\n\n"
                f"{web_context}"
            )

        client = Groq(api_key=GROQ_API_KEY)

        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": message,
                },
            ],
            temperature=0.2,
            max_tokens=100,
        )

        answer = response.choices[0].message.content
        return answer.strip() if answer else None

    except Exception as error:
        print(f"NIX online AI error: {error}")
        return None
