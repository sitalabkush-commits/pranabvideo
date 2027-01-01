from common import db, auth, s3

def handler(event, context):
    try:
        user_id = auth.get_user_id(event)
    except PermissionError:
        return auth.resp(401, {"error": "unauthorized"})

    jobs = db.list_jobs(user_id)
    out = []
    for j in jobs:
        out.append({
            "job_id": j["job_id"],
            "topic": j.get("topic", ""),
            "niche": j.get("niche", ""),
            "language": j.get("language_resolved", j.get("language", "")),
            "duration_seconds": j.get("duration_seconds", 0),
            "status": j.get("status", ""),
            "stage": j.get("stage", ""),
            "created_at": j.get("created_at", 0),
            "download_url": s3.generate_presigned(j["video_key"], 3600, f"pronab-video-{j['job_id']}.mp4") if j.get("status") == "DONE" and j.get("video_key") else None,
            "error": j.get("error"),
        })
    return auth.resp(200, {"jobs": out})
