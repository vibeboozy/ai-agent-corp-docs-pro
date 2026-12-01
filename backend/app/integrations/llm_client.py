# ANCHOR: integrations.llm_client
# PURPOSE: LLM API client for chat completions
# Dependencies: httpx
# CRITICAL: Never send PII to LLM
# DO: Use async client, handle errors gracefully
# DONT: Log or store prompts with sensitive data

from typing import Any

import httpx

from app.core.config import get_settings
from app.core.security import mask_pii
from app.utils.exceptions import ExternalServiceError
from app.utils.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class LLMClient:
    def __init__(self) -> None:
        self.base_url = settings.llm_base_url
        self.api_key = settings.llm_api_key
        self.model = settings.llm_model
        self.temperature = settings.llm_temperature
        self.max_tokens = settings.llm_max_tokens

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        system_prompt: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> dict[str, Any]:
        all_messages = []
        if system_prompt:
            all_messages.append({"role": "system", "content": system_prompt})
        all_messages.extend(messages)

        sanitized_messages = [{**m, "content": mask_pii(m["content"])} for m in all_messages]

        payload = {
            "model": self.model,
            "messages": sanitized_messages,
            "temperature": temperature or self.temperature,
            "max_tokens": max_tokens or self.max_tokens,
        }

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    json=payload,
                    headers=headers,
                )
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as e:
            logger.error("llm_http_error", status=e.response.status_code, detail=str(e))
            raise ExternalServiceError("LLM", "HTTP error occurred")
        except httpx.RequestError as e:
            logger.error("llm_request_error", detail=str(e))
            raise ExternalServiceError("LLM", "Request failed")

    async def generate_response(self, prompt: str, system_prompt: str | None = None) -> str:
        messages = [{"role": "user", "content": prompt}]
        result = await self.chat_completion(messages, system_prompt)
        return result["choices"][0]["message"]["content"]


llm_client = LLMClient()