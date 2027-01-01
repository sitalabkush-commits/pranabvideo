import json
from common import db, s3, bedrock


def handler(event, context):
    job_id = event["job_id"]
    job = db.get_job(job_id)
    script = s3.get_json(event["script_key"])
    result = bedrock.ask_json(
        "Score this short video script from 1 to 10 for clarity, natural language, "
        "engagement and safety. Return only JSON: {\"score\": 8}\n"
        + json.dumps(script, ensure_ascii=False), 0.1, quality=job.get("quality", "premium"))
    score = int(result.get("score", 0))
    attempts = int(job.get("quality_attempts", 0)) + 1
    db.update_job(job_id, quality_attempts=attempts, quality_score=score, updated_at=db.now_ts())

    passed = score >= 8 or (attempts >= 3 and score >= 6)
    if not passed and attempts >= 3:
        raise ValueError("script quality too low")

    by_name = {c["name"].lower(): c for c in job.get("characters", [])}
    scenes = []
    for i, s in enumerate(script["scenes"]):
        in_scene = []
        for n in s.get("characters", []) or []:
            c = by_name.get(str(n).lower())
            if c:
                in_scene.append({"name": c["name"], "relation": c.get("relation", ""),
                                 "image_key": c["image_key"]})
        scenes.append({
            "job_id": job_id, "scene_index": i,
            "quality": job.get("quality", "premium"),
            "narration": s.get("narration", ""),
            "visual_prompt": s.get("visual_prompt", ""),
            "needs_action": bool(s.get("needs_action", False)),
            "characters": in_scene,
            "place_image_key": job.get("place_image_key"),
            "image_mode": job.get("image_mode", "photo"),
            "color_style": job.get("color_style", "normal"),
            "colors": job.get("colors", []),
            "voice": job.get("voice", "female"),
            "language_resolved": job.get("language_resolved", "bn"),
        })
    return {"job_id": job_id, "pass": passed, "scenes": scenes}
