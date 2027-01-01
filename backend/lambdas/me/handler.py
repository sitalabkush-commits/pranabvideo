from common import db, auth


def handler(event, context):
    try:
        user_id = auth.get_user_id(event)
    except PermissionError:
        return auth.resp(401, {"error": "unauthorized"})
    user = db.ensure_user(user_id, auth.get_user_email(event), auth.get_user_name(event))
    name = auth.get_user_name(event) or user.get("name", "")
    return auth.resp(200, {"user_id": user_id, "name": name,
                           "email": user.get("email", ""),
                           "created_at": user.get("created_at", 0)})
