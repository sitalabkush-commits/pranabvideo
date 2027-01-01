"""Text: Groq (free) first, DeepSeek as backup. No Bedrock."""
import base64
import json
import urllib.request
from common.secrets import get_secret


def _chat(url, secret, body):
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + get_secret(secret).strip(),
                 "Content-Type": "application/json",
                 "User-Agent": "pronab-video/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        text = json.loads(r.read())["choices"][0]["message"]["content"]
    return json.loads(text[text.find("{"):text.rfind("}") + 1])


def ask_json(prompt: str, temperature: float, images: list | None = None, quality: str = "premium") -> dict:
    """images: list of (label, bytes, mime)."""
    system = {"role": "system", "content": "Reply with only one JSON object."}
    if not images:
        try:
            return _chat("https://api.groq.com/openai/v1/chat/completions", "pronab-video/groq-api-key",
                         {"model": "openai/gpt-oss-120b",
                          "messages": [system, {"role": "user", "content": prompt}],
                          "reasoning_effort": "low", "temperature": temperature,
                          "max_completion_tokens": 4000})
        except Exception as e:
            print("groq failed, using deepseek:", e)
    content = []
    for label, data, mime in (images or []):
        image_url = f"data:{mime};base64,{base64.b64encode(data).decode()}"
        content.append({"type": "text", "text": label})
        content.append({"type": "image_url", "image_url": {"url": image_url}})
    content.append({"type": "text", "text": prompt})
    return _chat("https://api.deepseek.com/chat/completions", "pronab-video/deepseek-api-key",
                 {"model": "deepseek-flash",
                  "messages": [system, {"role": "user", "content": content}],
                  "thinking": {"type": "disabled"}, "temperature": temperature,
                  "max_tokens": 8000})


def generate_image(prompt: str, quality: str = "premium") -> bytes | None:
    return None  # visual Lambda then uses a Pexels photo
