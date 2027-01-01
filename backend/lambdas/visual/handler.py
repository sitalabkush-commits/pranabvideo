import json
import urllib.parse
import urllib.request
from common import s3, config, bedrock
from common.secrets import get_secret

COLOR_HINT = {
    "bw": " Render in black and white only.",
}


def _mime(key: str) -> str:
    k = key.lower()
    return "image/png" if k.endswith(".png") else "image/webp" if k.endswith(".webp") else "image/jpeg"


def _pexels_image(prompt: str, api_key: str):
    q = urllib.parse.quote(prompt[:100])
    req = urllib.request.Request(
        f"https://api.pexels.com/v1/search?query={q}&per_page=1&orientation=portrait",
        headers={"Authorization": api_key})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            photos = json.loads(r.read().decode("utf-8")).get("photos", [])
        if photos:
            with urllib.request.urlopen(photos[0]["src"]["large2x"], timeout=30) as r2:
                return r2.read()
    except Exception:
        return None
    return None


def handler(event, context):
    job_id = event.get("job_id")
    idx = event.get("scene_index")
    prompt = event.get("visual_prompt", "")
    chars = event.get("characters", [])
    place = event.get("place_image_key")
    mode = event.get("image_mode", "photo")
    out = f"{config.IMAGE_PREFIX}{job_id}/scene_{idx:02d}"

    # Mode A: use the uploaded photos themselves (default, keeps faces exact)
    if mode == "photo" or chars:  # real faces always come from the uploaded photo
        src = chars[0]["image_key"] if chars else place
        if src:
            ext = src.rsplit(".", 1)[-1]
            s3.put_bytes(f"{out}.{ext}", s3.get_bytes(src), _mime(src))
            return {"job_id": job_id, "scene_index": idx, "image_key": f"{out}.{ext}", "generated": 0}

    # Stock mode: Pexels photo first, AI only if nothing is found
    if mode == "stock" and not chars:
        key = get_secret(config.PEXELS_SECRET)
        img = _pexels_image(prompt, key) if key else None
        if img:
            s3.put_bytes(out + ".jpg", img, "image/jpeg")
            return {"job_id": job_id, "scene_index": idx, "image_key": out + ".jpg", "generated": 0}

    # Mode B (or no photo available): generate from the text prompt
    text = (prompt + ", vertical 9:16, cinematic, high quality. Spooky and suspenseful only, "
            "no gore, nothing sexual or humiliating about the people shown."
            + COLOR_HINT.get(event.get("color_style"), ""))
    img = bedrock.generate_image(text, event.get("quality", "premium"))
    generated = 1 if img else 0
    if not img:
        pexels = get_secret(config.PEXELS_SECRET)
        if pexels:
            img = _pexels_image(prompt, pexels)
    if not img:
        raise ValueError("no image for scene")
    s3.put_bytes(out + ".jpg", img, "image/jpeg")
    return {"job_id": job_id, "scene_index": idx, "image_key": out + ".jpg", "generated": generated}
