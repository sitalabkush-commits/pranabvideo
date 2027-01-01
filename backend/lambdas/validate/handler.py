from common import db


def handler(event, context):
    job_id = event.get("job_id")
    if not job_id:
        raise ValueError("missing job_id")
    job = db.get_job(job_id)
    if not job or not job.get("user_id"):
        raise ValueError("job not found")
    db.update_job(job_id, status="RUNNING", stage="validated",
                  started_at=db.now_ts(), updated_at=db.now_ts())
    return {"job_id": job_id, "status": "RUNNING", "valid": True}
