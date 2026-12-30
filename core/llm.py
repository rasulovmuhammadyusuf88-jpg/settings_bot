from __future__ import annotations

from typing import Optional
from google import genai
from google.genai import types

import config


class GeminiClient:
    """Gemini API wrapper (o'zbek tiliga moslangan)."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or config.GEMINI_API_KEY
        self.model = model or config.GEMINI_MODEL
        self._client = genai.Client(api_key=self.api_key) if self.api_key else None

    @property
    def is_ready(self) -> bool:
        return self._client is not None

    def ask(
        self,
        prompt: str,
        system_instruction: str = "",
        temperature: float = 0.2,
    ) -> str:
        if not self._client:
            return (
                "[Gemini API ulanmagan] .env faylga GEMINI_API_KEY kiriting. "
                "Lokal skanerlar va tahlil agentlari API kalitsiz ham ishlaydi."
            )
        cfg = types.GenerateContentConfig(
            system_instruction=system_instruction or None,
            temperature=temperature,
        )
        response = self._client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=cfg,
        )
        return (response.text or "").strip()
