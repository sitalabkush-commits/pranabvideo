import json
from common import db, s3, config, bedrock, language

SAFETY = (
    "Safety rules: never write sexual, violent, gory or humiliating content about a real person "
    "whose photo is shown. Keep any ghost or horror story in a spooky, suspenseful style only: "
    "mystery, fog, whispers, shadows, no blood, no harm to the characters."
)


def _mime(key: str) -> str:
    k = key.lower()
    return "image/png" if k.endswith(".png") else "image/webp" if k.endswith(".webp") else "image/jpeg"


def handler(event, context):
    job_id = event["job_id"]
    job = db.get_job(job_id)
    lang = language.get_lang_config(job["language_resolved"])["name"]
    seconds = int(job.get("duration_seconds", 40))
    hook = ("Open with a strong hook in the first 3 seconds." if job.get("hook", True)
            else "No hook. Start calmly and directly with the story.")
    chars = job.get("characters", [])
    place = job.get("place_image_key")

    images, lines = [], []
    if place:
        images.append(("PLACE PHOTO (the story setting):", s3.get_bytes(place), _mime(place)))
        lines.append("Set the story in the place shown in the place photo; describe its real look.")
    for c in chars:
        rel = f", {c['relation']}" if c.get("relation") else ""
        images.append((f"CHARACTER PHOTO: {c['name']}{rel}", s3.get_bytes(c["image_key"]), _mime(c["image_key"])))
    if chars:
        who = "; ".join(f"{c['name']} ({c.get('relation') or 'character'})" for c in chars)
        lines.append(f"Characters, each looking like their photo: {who}. "
                     "Every named character must appear in the story and be given a part.")

    story = job.get("user_story", "")
    base = (f"Use this story written by the user as the base, keep its plot and ideas:\n{story}\n"
            if story else f"Topic and niche: {job['topic']} {job.get('niche', '')}\n")
    names = [c["name"] for c in chars]
    # sound effects the user uploaded to sfx/, for example wind_1.mp3 -> "wind"
    sfx = sorted({k.rsplit("/", 1)[-1].rsplit(".", 1)[0].split("_")[0].lower()
                  for k in s3.list_keys(config.SFX_PREFIX) if not k.endswith("/")})
    if sfx:
        lines.append(f'For each scene set "sfx" to one of {json.dumps(sfx)} only if that sound fits, else "".')
    prompt = (
        f"Write a vertical short video script in natural spoken {lang}.\n{base}"
        f"Tone: {job.get('tone', 'energetic')}\n" + "\n".join(lines) + "\n" + SAFETY + "\n"
        f"Narration must take about {seconds - 3} seconds to speak, never over {seconds}.\n"
        f"Use {max(5, seconds // 5)} scenes. {hook}\n"
        f"Allowed character names for the characters field: {json.dumps(names, ensure_ascii=False)}.\n"
        'Return only JSON: {"scenes":[{"narration":"...","visual_prompt":"English image description",'
        '"characters":["names shown in this scene"],"needs_action":false,"sfx":""}]}'
    )
    script = bedrock.ask_json(prompt, 0.8, images, job.get("quality", "premium"))
    if not script.get("scenes"):
        raise ValueError("script has no scenes")
    key = f"scripts/{job_id}.json"
    s3.put_json(key, json.dumps(script, ensure_ascii=False))
    db.update_job(job_id, stage="script", script_key=key, updated_at=db.now_ts())
    return {"job_id": job_id, "script_key": key}
