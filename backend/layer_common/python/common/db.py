import time
import uuid
from decimal import Decimal
import boto3
from boto3.dynamodb.conditions import Key
from common import config

_ddb = boto3.resource("dynamodb", region_name=config.AWS_REGION)
_jobs = _ddb.Table(config.JOBS_TABLE)
_users = _ddb.Table(config.USERS_TABLE)


def now_ts() -> int:
    return int(time.time())


def new_job_id() -> str:
    return uuid.uuid4().hex[:12]


def get_user(user_id: str):
    return _from_decimal(_users.get_item(Key={"user_id": user_id}).get("Item"))


def ensure_user(user_id: str, email: str = "", name: str = "") -> dict:
    item = get_user(user_id)
    if item:
        return item
    item = {"user_id": user_id, "email": email, "name": name, "created_at": now_ts()}
    _users.put_item(Item=item)
    return item


def count_jobs_since(user_id: str, since_ts: int) -> int:
    resp = _jobs.query(
        IndexName="user_id_created_at",
        KeyConditionExpression=Key("user_id").eq(user_id) & Key("created_at").gte(since_ts),
        Select="COUNT",
    )
    return int(resp.get("Count", 0))


def under_daily_limit(user_id: str) -> bool:
    day_start = int(time.time()) - (int(time.time()) % 86400)
    return count_jobs_since(user_id, day_start) < config.DAILY_JOB_LIMIT


def put_job(job: dict) -> None:
    _jobs.put_item(Item=_to_decimal(job))


def update_job(job_id: str, **fields) -> None:
    names = {f"#{k}": k for k in fields}
    values = {f":{k}": _to_decimal(v) for k, v in fields.items()}
    expr = "SET " + ", ".join(f"#{k} = :{k}" for k in fields)
    _jobs.update_item(Key={"job_id": job_id}, UpdateExpression=expr,
                      ExpressionAttributeNames=names, ExpressionAttributeValues=values)


def get_job(job_id: str):
    return _from_decimal(_jobs.get_item(Key={"job_id": job_id}).get("Item"))


def list_jobs(user_id: str, limit: int = 500) -> list:
    items, kwargs = [], dict(
        IndexName="user_id_created_at",
        KeyConditionExpression=Key("user_id").eq(user_id),
        ScanIndexForward=False)
    while len(items) < limit:
        resp = _jobs.query(**kwargs)
        items += resp.get("Items", [])
        if "LastEvaluatedKey" not in resp:
            break
        kwargs["ExclusiveStartKey"] = resp["LastEvaluatedKey"]
    return [_from_decimal(i) for i in items[:limit]]


def _to_decimal(obj):
    if isinstance(obj, dict):
        return {k: _to_decimal(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_to_decimal(i) for i in obj]
    if isinstance(obj, float):
        return Decimal(str(obj))
    if isinstance(obj, int) and not isinstance(obj, bool):
        return Decimal(obj)
    return obj


def _from_decimal(obj):
    if isinstance(obj, dict):
        return {k: _from_decimal(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_from_decimal(i) for i in obj]
    if isinstance(obj, Decimal):
        return int(obj) if obj % 1 == 0 else float(obj)
    return obj
