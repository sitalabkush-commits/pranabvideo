import json
import os

_PATH = os.path.join(os.path.dirname(__file__), "cost_config.json")


def _cfg():
    with open(_PATH, encoding="utf-8") as f:
        return json.load(f)


def estimate_inr(chars: int, script_calls: int, generated_images: int, input_photos: int, quality: str = "premium") -> float:
    c = _cfg()
    if quality != "economy":
        c.update(c["premium"])
    usd = (chars * c["tts_usd_per_character"]
           + script_calls * c["bedrock_script_usd_per_call"]
           + generated_images * c["bedrock_image_usd_per_generated_image"]
           + input_photos * c["bedrock_image_input_usd_per_photo"])
    return round(usd * c["usd_to_inr"] + c["lambda_and_stepfunctions_fixed_inr"], 2)
