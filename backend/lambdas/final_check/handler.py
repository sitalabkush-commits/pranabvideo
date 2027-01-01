import os
import subprocess
from common import db, s3

def _run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr

def handler(event, context):
    job_id = event.get("job_id")
    job = db.get_job(job_id)
    if not job:
        raise ValueError("job not found")

    video_key = job.get("video_key")
    if not video_key or not s3.head_exists(video_key):
        db.update_job(job_id, status="FAILED", error="video missing", updated_at=db.now_ts())
        return {"job_id": job_id, "valid": False, "error": "video missing"}

    tmp = f"/tmp/check_{job_id}.mp4"
    s3.download_file(video_key, tmp)
    rc, out, err = _run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", tmp,
    ])
    dur = float(out.strip()) if rc == 0 and out.strip() else 0.0

    # Check audio not silent
    rc2, _, err2 = _run([  # volumedetect prints to stderr
        "ffmpeg", "-i", tmp, "-af", "volumedetect", "-f", "null", "-",
    ])
    has_audio = rc2 == 0 and "mean_volume: -" in err2 and "mean_volume: -91" not in err2
    valid = dur <= 60.5 and dur >= 5.0 and has_audio
    db.update_job(job_id, status="CHECKED" if valid else "FAILED",
                  error=None if valid else "final check failed",
                  duration_final=dur, updated_at=db.now_ts())
    return {"job_id": job_id, "valid": valid, "duration": dur, "has_audio": has_audio}
