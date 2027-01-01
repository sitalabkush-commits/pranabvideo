"""Amazon Bedrock calls. Lambda uses its IAM role, so no API key is needed."""
import base64
import json
import boto3
from botocore.config import Config
from common import config

_cfg = Config(read_timeout=280, retries={"max_attempts": 4, "mode": "adaptive"})
_text = boto3.client("bedrock-runtime", region_name=config.AWS_REGION, config=_cfg)
_image = boto3.client("bedrock-runtime", region_name=config.IMAGE_REGION, config=_cfg)


def ask_json(prompt: str, temperature: float, images: list | None = None, quality: str = "premium") -> dict:
    """images: list of (label, bytes, mime)."""
    content = []
    for label, data, mime in (images or []):
        content.append({"text": label})
        content.append({"image": {"format": mime.split("/")[1], "source": {"bytes": data}}})
    content.append({"text": prompt})
    premium = quality != "economy"
    # the Claude model takes no temperature setting, and needs more output room
    params = {"maxTokens": 16000} if premium else {"temperature": temperature, "maxTokens": 4000}
    r = _text.converse(modelId=config.PREMIUM_SCRIPT_MODEL if premium else config.SCRIPT_MODEL,
                       messages=[{"role": "user", "content": content}],
                       inferenceConfig=params)
    text = "".join(p.get("text", "") for p in r["output"]["message"]["content"])
    return json.loads(text[text.find("{"):text.rfind("}") + 1])


def generate_image(prompt: str, quality: str = "premium") -> bytes | None:
    try:
        r = _image.invoke_model(modelId=config.IMAGE_MODEL if quality == "economy" else config.PREMIUM_IMAGE_MODEL, body=json.dumps(
            {"prompt": prompt[:9000], "aspect_ratio": "9:16", "output_format": "jpeg"}))
        out = json.loads(r["body"].read())
        if out.get("images") and not (out.get("finish_reasons") or [None])[0]:
            return base64.b64decode(out["images"][0])
    except Exception as e:
        print("bedrock image failed:", e)
    return None
