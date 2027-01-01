import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from common import config

_s3 = boto3.client(
    "s3",
    region_name=config.AWS_REGION,
    config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
)


def put_json(key: str, data: bytes | str, content_type: str = "application/json") -> None:
    if isinstance(data, str):
        data = data.encode("utf-8")
    _s3.put_object(Bucket=config.ASSETS_BUCKET, Key=key, Body=data, ContentType=content_type)


def get_json(key: str):
    import json
    obj = _s3.get_object(Bucket=config.ASSETS_BUCKET, Key=key)
    return json.loads(obj["Body"].read().decode("utf-8"))


def put_bytes(key: str, data: bytes, content_type: str) -> None:
    _s3.put_object(Bucket=config.ASSETS_BUCKET, Key=key, Body=data, ContentType=content_type)


def upload_file(local_path: str, key: str, content_type: str) -> None:
    _s3.upload_file(local_path, config.ASSETS_BUCKET, key,
                    ExtraArgs={"ContentType": content_type})


def download_file(key: str, local_path: str) -> None:
    _s3.download_file(config.ASSETS_BUCKET, key, local_path)


def generate_presigned(key: str, expiry: int = config.PRESIGN_EXPIRY, download_name: str = "") -> str:
    params = {"Bucket": config.ASSETS_BUCKET, "Key": key}
    if download_name:
        params["ResponseContentDisposition"] = f'attachment; filename="{download_name}"'
    return _s3.generate_presigned_url("get_object", Params=params, ExpiresIn=expiry)


def head_exists(key: str) -> bool:
    try:
        _s3.head_object(Bucket=config.ASSETS_BUCKET, Key=key)
        return True
    except ClientError:
        return False


def list_keys(prefix: str, max_keys: int = 200) -> list[str]:
    resp = _s3.list_objects_v2(Bucket=config.ASSETS_BUCKET, Prefix=prefix, MaxKeys=max_keys)
    return [o["Key"] for o in resp.get("Contents", [])]


def presign_put(key: str, content_type: str, expiry: int = config.UPLOAD_URL_EXPIRY) -> str:
    return _s3.generate_presigned_url(
        "put_object",
        Params={"Bucket": config.ASSETS_BUCKET, "Key": key, "ContentType": content_type},
        ExpiresIn=expiry,
    )


def get_bytes(key: str) -> bytes:
    return _s3.get_object(Bucket=config.ASSETS_BUCKET, Key=key)["Body"].read()


def head_size(key: str) -> int:
    try:
        return int(_s3.head_object(Bucket=config.ASSETS_BUCKET, Key=key)["ContentLength"])
    except ClientError:
        return -1


def delete_keys(keys: list) -> None:
    for i in range(0, len(keys), 500):
        chunk = keys[i:i + 500]
        if chunk:
            _s3.delete_objects(Bucket=config.ASSETS_BUCKET,
                               Delete={"Objects": [{"Key": k} for k in chunk]})
