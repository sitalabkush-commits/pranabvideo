import json
from common import config


def _claims(event: dict) -> dict:
    return (event.get("requestContext", {}).get("authorizer", {})
            .get("jwt", {}).get("claims", {}))


def get_user_id(event: dict) -> str:
    user_id = _claims(event).get("sub")
    if not user_id:
        raise PermissionError("Unauthorized")
    return user_id


def get_user_email(event: dict) -> str:
    return _claims(event).get("email", "")


def get_user_name(event: dict) -> str:
    c = _claims(event)
    name = c.get("name") or c.get("given_name") or ""
    if not name and c.get("email"):
        name = c["email"].split("@")[0]
    return name


def resp(status: int, body, headers: dict | None = None) -> dict:
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": config.CORS_ORIGINS,
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
            **(headers or {}),
        },
        "body": json.dumps(body, ensure_ascii=False),
    }
