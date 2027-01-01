import json
import re
from common import db, s3, auth, config, language

_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")


def _check_image(key: str, user_id: str) -> bool:
    if not isinstance(key, str) or not key.startswith(f"{config.UPLOAD_PREFIX}{user_id}/") or ".." in key:
        return False
    size = s3.head_size(key)
    if size <= 0:
        return False
    if size > config.MAX_UPLOAD_BYTES:
        s3.delete_keys([key])
        return False
    return True


def handler(event, context):
    try:
        user_id = auth.get_user_id(event)
    except PermissionError:
        return auth.resp(401, {"error": "unauthorized"})
    email = auth.get_user_email(event)

    body = json.loads(event.get("body") or "{}")
    topic = str(body.get("topic", "")).strip()
    user_story = str(body.get("story", "")).strip()[:4000]
    niche = str(body.get("niche", "")).strip()
    duration = int(body.get("duration_seconds", 40))
    tone = body.get("tone", "energetic")
    voice = "male" if body.get("voice") == "male" else "female"
    image_mode = body.get("image_mode") if body.get("image_mode") in ("generated", "stock") else "photo"
    quality = "economy" if body.get("quality") == "economy" else "premium"
    color_style = body.get("color_style", "normal")
    colors = [c for c in (body.get("colors") or []) if isinstance(c, str) and _COLOR.match(c)][:3]
    if color_style not in ("normal", "bw", "custom"):
        color_style = "normal"
    if color_style == "custom" and len(colors) < 2:
        return auth.resp(400, {"error": "choose at least 2 colours"})

    if not topic and not user_story:
        return auth.resp(400, {"error": "topic or story required"})
    if not topic:
        topic = user_story[:80]
    if duration < config.MIN_DURATION_SECONDS or duration > config.MAX_DURATION_SECONDS:
        return auth.resp(400, {"error": f"duration must be {config.MIN_DURATION_SECONDS}-{config.MAX_DURATION_SECONDS}"})

    lang_code = language.resolve_language(body.get("language"), topic + " " + user_story)
    if not lang_code:
        return auth.resp(400, {"error": "language_unsupported",
                               "message": "This language is not available yet. Please choose one from the list."})

    place_key = body.get("place_image_key") or None
    if place_key and not _check_image(place_key, user_id):
        return auth.resp(400, {"error": "invalid place photo"})
    chars_in = body.get("characters") or []
    if len(chars_in) > config.MAX_CHARACTERS:
        return auth.resp(400, {"error": f"at most {config.MAX_CHARACTERS} characters"})
    characters = []
    for c in chars_in:
        if not _check_image(c.get("image_key"), user_id):
            return auth.resp(400, {"error": "invalid character photo"})
        characters.append({"image_key": c["image_key"],
                           "name": str(c.get("name", "")).strip()[:40] or "Character",
                           "relation": str(c.get("relation", "")).strip()[:40]})

    db.ensure_user(user_id, email, auth.get_user_name(event))
    if not db.under_daily_limit(user_id):
        return auth.resp(429, {"error": "daily_limit_reached",
                               "message": "Daily video limit reached. Try again tomorrow."})

    job_id = db.new_job_id()
    job = {
        "job_id": job_id, "user_id": user_id, "email": email,
        "niche": niche, "topic": topic, "user_story": user_story,
        "language": lang_code, "language_resolved": lang_code,
        "duration_seconds": duration,
        "subtitles": bool(body.get("subtitles", True)),
        "hook": bool(body.get("hook", True)),
        "music": bool(body.get("music", True)),
        "tone": tone, "voice": voice,
        "quality": quality, "image_mode": image_mode, "color_style": color_style, "colors": colors,
        "place_image_key": place_key, "characters": characters,
        "status": "QUEUED", "stage": "created",
        "created_at": db.now_ts(), "updated_at": db.now_ts(),
    }
    db.put_job(job)

    if config.STATE_MACHINE_ARN:
        import boto3
        boto3.client("stepfunctions", region_name=config.AWS_REGION).start_execution(
            stateMachineArn=config.STATE_MACHINE_ARN,
            name=f"job-{job_id}",
            input=json.dumps({"job_id": job_id}),
        )
    return auth.resp(200, {"job_id": job_id, "status": "QUEUED"})
