from common import db, s3, cost, config


def handler(event, context):
    job_id = event.get("job_id")
    job = db.get_job(job_id)
    video_key = job.get("video_key") if job else None
    if not video_key or not s3.head_exists(video_key):
        db.update_job(job_id, status="FAILED", error="video missing", updated_at=db.now_ts())
        return {"job_id": job_id, "error": "video missing"}

    photos = len(job.get("characters", [])) + (1 if job.get("place_image_key") else 0)
    attempts = int(job.get("quality_attempts", 1))
    gen = int(job.get("generated_images", 0))
    est = cost.estimate_inr(int(job.get("tts_chars", 0)), attempts * 2, gen,
                            attempts * photos + gen * min(photos, 3), job.get("quality", "premium"))
    db.update_job(job_id, status="DONE", stage="done", estimated_cost_inr=est,
                  completed_at=db.now_ts(), updated_at=db.now_ts())

    # Privacy: delete uploaded photos and temporary files
    keys = [c["image_key"] for c in job.get("characters", [])]
    if job.get("place_image_key"):
        keys.append(job["place_image_key"])
    for prefix in (f"{config.AUDIO_PREFIX}{job_id}/", f"{config.IMAGE_PREFIX}{job_id}/"):
        keys += s3.list_keys(prefix)
    s3.delete_keys(keys)
    return {"job_id": job_id, "status": "DONE", "estimated_cost_inr": est}
