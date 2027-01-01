import time
from common import db, auth, s3


def handler(event, context):
    try:
        user_id = auth.get_user_id(event)
    except PermissionError:
        return auth.resp(401, {"error": "unauthorized"})
    jobs = db.list_jobs(user_id)
    month = time.strftime("%Y-%m")
    done = [j for j in jobs if j.get("status") == "DONE"]
    this_month = [j for j in jobs if time.strftime("%Y-%m", time.gmtime(j.get("created_at", 0))) == month]
    total_cost = round(sum(float(j.get("estimated_cost_inr", 0)) for j in done), 2)
    videos = []
    for j in jobs:
        url = dl = None
        if j.get("status") == "DONE" and j.get("video_key"):
            url = s3.generate_presigned(j["video_key"], 3600)
            dl = s3.generate_presigned(j["video_key"], 3600, f"pronab-video-{j['job_id']}.mp4")
        videos.append({
            "job_id": j["job_id"], "created_at": j.get("created_at", 0),
            "topic": j.get("topic", ""), "language": j.get("language_resolved", ""),
            "duration_seconds": j.get("duration_final") or j.get("duration_seconds", 0),
            "status": j.get("status", ""),
            "estimated_cost_inr": j.get("estimated_cost_inr"),
            "video_url": url, "download_url": dl,
        })
    return auth.resp(200, {
        "total_videos": len(jobs), "videos_done": len(done),
        "videos_this_month": len(this_month),
        "estimated_total_cost_inr": total_cost,
        "estimated_per_video_inr": round(total_cost / len(done), 2) if done else 0,
        "note": "Cost numbers are estimates, not the real bill.",
        "videos": videos,
    })
