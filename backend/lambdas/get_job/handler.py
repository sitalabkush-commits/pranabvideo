from common import db, auth, s3

def handler(event, context):
    try:
        user_id = auth.get_user_id(event)
    except PermissionError:
        return auth.resp(401, {"error": "unauthorized"})

    job_id = event.get("pathParameters", {}).get("id")
    if not job_id:
        return auth.resp(400, {"error": "missing job id"})

    job = db.get_job(job_id)
    if not job or job.get("user_id") != user_id:
        return auth.resp(404, {"error": "job not found"})

    download_url = None
    if job.get("status") == "DONE" and job.get("video_key"):
        download_url = s3.generate_presigned(job["video_key"], 3600, f"pronab-video-{job_id}.mp4")

    return auth.resp(200, {
        "job_id": job["job_id"],
        "status": job.get("status", ""),
        "stage": job.get("stage", ""),
        "topic": job.get("topic", ""),
        "niche": job.get("niche", ""),
        "language": job.get("language_resolved", job.get("language", "")),
        "duration_seconds": job.get("duration_seconds", 0),
        "download_url": download_url,
        "error": job.get("error"),
        "created_at": job.get("created_at", 0),
    })
