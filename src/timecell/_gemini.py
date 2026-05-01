"""Tiny shared helper for Gemini calls.

Handles the two failure modes Gemini's free tier throws at us:
- 503 (transient overload): retry with exponential backoff
- 429 (daily quota exhausted): fall back to a sibling model with a
  separate quota bucket (e.g. flash -> flash-lite)
"""

from __future__ import annotations

import os
import time

# Ordered fallback chain. Each model has its own daily free-tier quota,
# so when one hits 429 the next still has budget left.
DEFAULT_MODEL_CHAIN = (
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
)


def call_gemini_structured(
    prompt: str,
    response_schema: type,
    model: str | None = None,
    temperature: float = 0.4,
    max_attempts_per_model: int = 4,
) -> str:
    """Call Gemini with a Pydantic response schema.

    On 503 we retry the same model with backoff. On 429 we move to the next
    model in the chain. If `model` is given explicitly we use only that one.
    """
    from google import genai
    from google.genai import errors

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    chain = (model,) if model else DEFAULT_MODEL_CHAIN

    last_err: Exception | None = None
    for current_model in chain:
        for attempt in range(max_attempts_per_model):
            try:
                response = client.models.generate_content(
                    model=current_model,
                    contents=prompt,
                    config={
                        "response_mime_type": "application/json",
                        "response_schema": response_schema,
                        "temperature": temperature,
                    },
                )
                if not response.text:
                    raise RuntimeError("Gemini returned an empty response")
                return response.text
            except errors.ServerError as exc:
                last_err = exc
                if attempt < max_attempts_per_model - 1:
                    time.sleep(2 ** attempt)
            except errors.ClientError as exc:
                last_err = exc
                # 429 = quota exhausted. Skip to next model in the chain.
                if exc.code == 429:
                    break
                raise

    raise RuntimeError(
        f"Gemini call failed across all fallback models {chain}: {last_err}"
    )
