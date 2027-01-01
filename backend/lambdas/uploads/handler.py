import json
import uuid
from common import s3, auth, config


def handler(event, context):
    """POST /api/uploads -> presigned PUT URLs for private photos.
    Body: {"temp_id": optional, "files": [{"kind": "place"|"character", "content_type": "image/jpeg", "size": 12345}]}"""
    try:
        user_id = auth.get_user_id(event)
    except PermissionError:
        return auth.resp(401, {"error": "unauthorized"})
    body = json.loads(event.get("body") or "{}")
    files = body.get("files") or []
    if not files or len(files) > config.MAX_CHARACTERS + 1:
        return auth.resp(400, {"error": "between 1 and 3 files allowed"})
    temp_id = "".join(c for c in str(body.get("temp_id") or "") if c.isalnum())[:32] or uuid.uuid4().hex[:12]
    out = []
    for i, f in enumerate(files):
        ctype = f.get("content_type", "")
        if ctype not in config.ALLOWED_IMAGE_TYPES:
            return auth.resp(400, {"error": "only jpeg, png and webp images are allowed"})
        if int(f.get("size", 0)) > config.MAX_UPLOAD_BYTES:
            return auth.resp(400, {"error": "each image must be 8 MB or smaller"})
        kind = "place" if f.get("kind") == "place" else "character"
        key = f"{config.UPLOAD_PREFIX}{user_id}/{temp_id}/{kind}_{i}_{uuid.uuid4().hex[:6]}.{config.ALLOWED_IMAGE_TYPES[ctype]}"
        out.append({"kind": kind, "key": key, "content_type": ctype,
                    "upload_url": s3.presign_put(key, ctype)})
    return auth.resp(200, {"temp_id": temp_id, "files": out})
