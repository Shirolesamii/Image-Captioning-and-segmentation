from __future__ import annotations

from typing import Optional

import torch
from PIL import Image
from transformers import pipeline


class CaptionGenerator:
    """Generate captions for images using a pretrained image-to-text model."""

    def __init__(
        self,
        model_name: str = "nlpconnect/vit-gpt2-image-captioning",
        max_new_tokens: int = 30,
    ) -> None:
        self.max_new_tokens = max_new_tokens
        device = 0 if torch.cuda.is_available() else -1

        try:
            self._pipe = pipeline("image-to-text", model=model_name, device=device)
        except Exception:
            self._pipe = pipeline(
                "image-to-text",
                model="Salesforce/blip-image-captioning-base",
                device=device,
            )

    def generate_caption(self, image: Image.Image, prompt: Optional[str] = None) -> str:
        text_prompt = (prompt or "Describe this image:").strip()

        calls = [
            lambda: self._pipe(image, max_new_tokens=self.max_new_tokens),
            lambda: self._pipe(image),
        ]

        last_error: Optional[Exception] = None
        result = None
        for call in calls:
            try:
                result = call()
                break
            except Exception as exc:
                last_error = exc

        if result is None:
            return f"Caption unavailable. Model error: {last_error}"

        caption = ""
        if isinstance(result, list) and result:
            item = result[0]
            if isinstance(item, dict):
                caption = str(item.get("generated_text") or item.get("text") or "").strip()
            else:
                caption = str(item).strip()
        elif isinstance(result, dict):
            caption = str(result.get("generated_text") or result.get("text") or "").strip()

        if not caption:
            caption = str(result).strip()

        if caption.lower().startswith(text_prompt.lower()):
            caption = caption[len(text_prompt) :].strip(" :,-")

        if prompt and not caption.lower().startswith(prompt.strip().lower()):
            return f"{prompt.strip()} {caption}".strip()

        return caption
