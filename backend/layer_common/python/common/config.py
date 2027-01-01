import os

AWS_REGION = os.environ.get("AWS_REGION", "ap-south-1")

JOBS_TABLE = os.environ["JOBS_TABLE"]
USERS_TABLE = os.environ["USERS_TABLE"]
ASSETS_BUCKET = os.environ["ASSETS_BUCKET"]

MUSIC_PREFIX = "music/"
VIDEO_PREFIX = "videos/"
AUDIO_PREFIX = "audio/"
IMAGE_PREFIX = "images/"
UPLOAD_PREFIX = "uploads/"

SCRIPT_MODEL = os.environ.get("SCRIPT_MODEL", "global.amazon.nova-2-lite-v1:0")
IMAGE_MODEL = os.environ.get("IMAGE_MODEL", "stability.stable-image-core-v1:1")
PREMIUM_SCRIPT_MODEL = os.environ.get("PREMIUM_SCRIPT_MODEL", "global.anthropic.claude-sonnet-5-6")
PREMIUM_IMAGE_MODEL = os.environ.get("PREMIUM_IMAGE_MODEL", "stability.stable-image-ultra-v1:1")
SFX_PREFIX = "sfx/"
IMAGE_REGION = os.environ.get("IMAGE_REGION", "us-west-2")

# Secret names in AWS Secrets Manager (names, not ARNs)
GOOGLE_TTS_SECRET = os.environ.get("GOOGLE_TTS_SECRET", "pronab-video/google-tts-key")
PEXELS_SECRET = os.environ.get("PEXELS_SECRET", "pronab-video/pexels-api-key")

STATE_MACHINE_ARN = os.environ.get("STATE_MACHINE_ARN", "")

# Safety limit: videos per user per day (edit in template.yaml)
DAILY_JOB_LIMIT = int(os.environ.get("DAILY_JOB_LIMIT", "10"))
MAX_DURATION_SECONDS = 60
MIN_DURATION_SECONDS = 25

MAX_CHARACTERS = 2
MAX_UPLOAD_BYTES = 8 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}

PRESIGN_EXPIRY = 7 * 24 * 3600
UPLOAD_URL_EXPIRY = 900

VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
VIDEO_FPS = 30
LUFS_TARGET = -14.0

CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")
