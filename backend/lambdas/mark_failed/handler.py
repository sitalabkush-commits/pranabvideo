from common import db, s3


def handler(event, context):
    """A failed job is simply marked FAILED. Uploaded photos are deleted."""
    job_id = event.get("job_id")
    err = event.get("error") or {}
    msg = (err.get("Cause") or err.get("Error") or "failed")[:300] if isinstance(err, dict) else str(err)[:300]
    job = db.get_job(job_id) if job_id else None
    if job:
        db.update_job(job_id, status="FAILED", error=job.get("error") or msg, updated_at=db.now_ts())
        keys = [c["image_key"] for c in job.get("characters", [])]
        if job.get("place_image_key"):
            keys.append(job["place_image_key"])
        s3.delete_keys(keys)
    return {"job_id": job_id, "status": "FAILED"}
