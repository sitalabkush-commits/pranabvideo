import boto3
from common import config

_sm = boto3.client("secretsmanager", region_name=config.AWS_REGION)
_cache = {}


def get_secret(name: str) -> str:
    if name not in _cache:
        try:
            _cache[name] = _sm.get_secret_value(SecretId=name)["SecretString"].strip()
        except Exception:
            _cache[name] = ""
    return _cache[name]
