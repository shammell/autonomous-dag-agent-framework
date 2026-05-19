import asyncio
from typing import Dict, Any
from groq import Groq


class GroqClient:
    def __init__(self, api_key: str, model: str = "llama-3.1-8b-instant"):
        self.client = Groq(api_key=api_key)
        self.model = model

    async def generate_answer(
        self,
        system_prompt: str,
        user_query: str,
        temperature: float = 0.2,
        max_tokens: int = 500,
    ) -> Dict[str, Any]:
        """
        Call Groq API with retry logic.

        Args:
            system_prompt: System message with context
            user_query: User question
            temperature: Sampling temperature (0.0-1.0)
            max_tokens: Max output tokens

        Returns:
            {"answer": str, "usage": {"input_tokens": int, "output_tokens": int}}
        """
        max_retries = 3
        retry_delay = 1

        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_query},
                    ],
                    temperature=temperature,
                    max_tokens=max_tokens,
                )

                return {
                    "answer": response.choices[0].message.content,
                    "usage": {
                        "input_tokens": response.usage.prompt_tokens,
                        "output_tokens": response.usage.completion_tokens,
                    },
                }
            except Exception as e:
                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 2
                else:
                    raise RuntimeError(f"Groq API error after {max_retries} attempts: {str(e)}")
