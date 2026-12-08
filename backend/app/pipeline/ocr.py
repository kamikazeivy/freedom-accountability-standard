import base64

from app.core.config import get_settings
from app.pipeline.anthropic_client import get_client

OCR_PROMPT = (
    "Transcribe every piece of legible text in this image, verbatim, preserving "
    "layout order (top to bottom, left to right). If there is no legible text, "
    "reply with exactly: NO_TEXT_FOUND. Do not summarize, do not describe the "
    "image, do not add commentary — transcription only."
)


def ocr_image(image_bytes: bytes, media_type: str) -> str | None:
    """Runs OCR via a vision-capable Claude call. Returns None (not an empty
    string) when there is genuinely no text, so callers can distinguish
    'checked, nothing there' from 'not checked yet'."""

    settings = get_settings()
    client = get_client()

    response = client.messages.create(
        model=settings.ocr_model,
        max_tokens=4096,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": base64.b64encode(image_bytes).decode("ascii"),
                        },
                    },
                    {"type": "text", "text": OCR_PROMPT},
                ],
            }
        ],
    )

    text = "".join(block.text for block in response.content if block.type == "text").strip()
    if not text or text == "NO_TEXT_FOUND":
        return None
    return text
