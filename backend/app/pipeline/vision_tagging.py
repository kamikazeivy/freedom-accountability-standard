import base64
import json
from dataclasses import dataclass

from app.core.config import get_settings
from app.pipeline.anthropic_client import get_client

TAGGING_PROMPT = (
    "Look at this image and respond with ONLY a JSON object, no other text, "
    'shaped like: {"caption": "<one sentence describing what this image shows>", '
    '"tags": ["<lowercase single or two-word tag>", ...]}. '
    "Give 3 to 8 tags covering: subject matter, setting, any visible document/app type, "
    "and any visible entities (people, brands, place names) if identifiable. "
    "Do not guess identities you are not confident about."
)


@dataclass
class VisionTaggingResult:
    caption: str
    tags: list[str]


def tag_image(image_bytes: bytes, media_type: str) -> VisionTaggingResult:
    settings = get_settings()
    client = get_client()

    response = client.messages.create(
        model=settings.vision_tagging_model,
        max_tokens=1024,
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
                    {"type": "text", "text": TAGGING_PROMPT},
                ],
            }
        ],
    )

    raw = "".join(block.text for block in response.content if block.type == "text").strip()
    try:
        parsed = json.loads(raw)
        return VisionTaggingResult(caption=parsed.get("caption", ""), tags=parsed.get("tags", []))
    except (json.JSONDecodeError, AttributeError):
        # The model is expected to return clean JSON per the prompt; if it
        # doesn't, surface the raw text as the caption rather than crash the
        # pipeline or silently invent tags.
        return VisionTaggingResult(caption=raw, tags=[])
