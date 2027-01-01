import json
import base64
import urllib.request
from common import s3, config, language
from common.secrets import get_secret


def _tts_request(text: str, voice: str, lang: str, api_key: str) -> dict:
    body = {
        "input": {"text": text},
        "voice": {"languageCode": lang, "name": voice},
        "audioConfig": {"audioEncoding": "MP3"},
    }
    req = urllib.request.Request(
        "https://texttospeech.googleapis.com/v1/text:synthesize",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def handler(event, context):
    job_id = event.get("job_id")
    idx = event.get("scene_index")
    narration = event.get("narration", "")
    if not narration:
        raise ValueError("empty narration")
    cfg = language.get_lang_config(event.get("language_resolved", "bn"))
    voice = cfg["voices"].get(event.get("voice", "female"), cfg["voices"]["female"])
    result = _tts_request(narration, voice, cfg["tts_lang"], get_secret(config.GOOGLE_TTS_SECRET))
    if not result.get("audioContent"):
        raise ValueError("tts failed")
    key = f"{config.AUDIO_PREFIX}{job_id}/scene_{idx:02d}.mp3"
    s3.put_bytes(key, base64.b64decode(result["audioContent"]), "audio/mpeg")
    return {"job_id": job_id, "scene_index": idx, "audio_key": key, "chars": len(narration)}
