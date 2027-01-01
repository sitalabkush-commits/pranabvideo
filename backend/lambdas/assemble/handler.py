import os
import random
import shutil
import subprocess
import tempfile
from common import db, s3, config, language

FONT_DIR = "/opt/fonts"


def _run(cmd, cwd=None):
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    if p.returncode != 0:
        raise RuntimeError("ffmpeg failed: " + p.stderr[-600:])
    return p.stdout


def _duration(path: str) -> float:
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=noprint_wrappers=1:nokey=1", path],
                       capture_output=True, text=True)
    try:
        return float(p.stdout.strip())
    except ValueError:
        return 0.0


def _pick_music(tone: str):
    keys = [k for k in s3.list_keys(config.MUSIC_PREFIX) if not k.endswith("/")]
    if not keys:
        return None
    moods = {"energetic": ["energetic", "upbeat"], "calm": ["calm", "ambient"],
             "emotional": ["emotional", "sad"], "funny": ["funny", "playful"],
             "suspense": ["suspense", "tense", "dark"]}.get(tone, ["calm"])
    matched = [k for k in keys if any(m in k.lower() for m in moods)]
    return random.choice(matched or keys)


# ---------- subtitles (ASS, burned in with the subtitles filter) ----------
def _ts(t: float) -> str:
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def _chunks(text: str, per: int = 4):
    words = text.split()
    return [" ".join(words[i:i + per]) for i in range(0, len(words), per)]


def _build_ass(items, font_name: str) -> str:
    """items: list of (narration, start, duration). Timing is estimated from text length."""
    head = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n\n"
        "[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,"
        "BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,"
        "Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
        f"Style: Default,{font_name},68,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,"
        "100,100,0,0,1,5,2,2,60,60,300,1\n\n"
        "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n")
    lines = []
    for text, start, dur in items:
        parts = _chunks(text.replace("{", "(").replace("}", ")").replace("\\", " "))
        total = sum(len(p) for p in parts) or 1
        t = start
        for p in parts:
            d = dur * len(p) / total
            lines.append(f"Dialogue: 0,{_ts(t)},{_ts(t + d)},Default,,0,0,0,,{p}")
            t += d
    return head + "\n".join(lines) + "\n"


# ---------- colour style ----------
def _hex(c: str):
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def _color_filter(style: str, colors: list) -> str:
    if style == "bw":
        return "hue=s=0"
    if style == "custom" and len(colors) >= 2:
        rgb = [_hex(c) for c in colors[:3]]
        exprs = []
        for ch in range(3):
            v = [c[ch] for c in rgb]
            if len(v) == 2:
                e = f"{v[0]}+({v[1]}-{v[0]})*val/255"
            else:
                e = (f"if(lt(val,128),{v[0]}+({v[1]}-{v[0]})*val/128,"
                     f"{v[1]}+({v[2]}-{v[1]})*(val-128)/127)")
            exprs.append(e)
        return ("hue=s=0,format=rgb24,"
                f"lutrgb=r='{exprs[0]}':g='{exprs[1]}':b='{exprs[2]}',format=yuv420p")
    return ""


# ---------- scene clip ----------
def _pick_sfx(name: str):
    if not name:
        return None
    keys = [k for k in s3.list_keys(config.SFX_PREFIX)
            if k.rsplit("/", 1)[-1].rsplit(".", 1)[0].split("_")[0].lower() == name.lower()]
    return random.choice(keys) if keys else None


def _make_scene(image_path, audio_path, out_path, dur, zoom_in, spooky, sfx_path=None):
    frames = max(1, int(dur * config.VIDEO_FPS))
    if zoom_in:
        z = "min(zoom+0.0012,1.25)"
    else:
        z = "if(lte(zoom,1.0),1.25,max(1.001,zoom-0.0012))"
    chain = [
        # scale to the output size first so zoompan works on a small image
        f"scale={config.VIDEO_WIDTH}:{config.VIDEO_HEIGHT}:force_original_aspect_ratio=increase",
        f"crop={config.VIDEO_WIDTH}:{config.VIDEO_HEIGHT}",
        f"zoompan=z='{z}':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"s={config.VIDEO_WIDTH}x{config.VIDEO_HEIGHT}:fps={config.VIDEO_FPS}",
    ]
    if spooky:  # dark, fog, vignette, flicker (photo style)
        chain += ["eq=brightness='-0.08+0.03*sin(2*PI*t*9)':saturation=0.8:eval=frame",
                  "colorlevels=rimin=0.06:gimin=0.06:bimin=0.07",
                  "vignette=PI/4"]
    chain.append("format=yuv420p")
    extra, maps = [], ["-map", "0:v", "-map", "1:a"]
    if sfx_path:  # quieter than the voice, cut to the scene length, short fade out
        extra = ["-i", sfx_path, "-filter_complex",
                 f"[2:a]atrim=0:{dur:.2f},volume=0.35,afade=t=out:st={max(0, dur - 0.5):.2f}:d=0.5[fx];"
                 "[1:a][fx]amix=inputs=2:duration=first:normalize=0[a]"]
        maps = ["-map", "0:v", "-map", "[a]"]
    _run(["ffmpeg", "-y", "-i", image_path, "-i", audio_path, *extra, *maps,
          "-vf", ",".join(chain), "-t", f"{dur:.2f}",
          "-c:v", "libx264", "-preset", "fast", "-crf", "23",
          "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", "-shortest", out_path])


def handler(event, context):
    job_id = event["job_id"]
    job = db.get_job(job_id)
    if not job:
        raise ValueError("job not found")
    scenes = event.get("scenes") or []
    if not scenes:
        raise ValueError("no scenes")
    lang_cfg = language.get_lang_config(job.get("language_resolved", "bn"))
    script = s3.get_json(job["script_key"])["scenes"]
    spooky = job.get("tone") == "suspense" and job.get("image_mode", "photo") == "photo"
    db.update_job(job_id, status="RENDERING", stage="assemble", updated_at=db.now_ts())

    work = tempfile.mkdtemp(prefix="assemble_")
    try:
        files, items, t0, tts_chars, gen = [], [], 0.0, 0, 0
        for i, sc in enumerate(scenes):
            if not sc.get("audio_key") or not sc.get("image_key"):
                continue
            a = os.path.join(work, f"a_{i:02d}.mp3")
            ext = sc["image_key"].rsplit(".", 1)[-1]
            im = os.path.join(work, f"i_{i:02d}.{ext}")
            s3.download_file(sc["audio_key"], a)
            s3.download_file(sc["image_key"], im)
            dur = _duration(a) or 4.0
            out = os.path.join(work, f"s_{i:02d}.mp4")
            fx = None
            fx_key = _pick_sfx(str(script[i].get("sfx") or "")) if i < len(script) else None
            if fx_key:
                fx = os.path.join(work, f"x_{i:02d}.{fx_key.rsplit('.', 1)[-1]}")
                s3.download_file(fx_key, fx)
            _make_scene(im, a, out, dur, i % 2 == 0, spooky, fx)
            files.append(out)
            text = script[i]["narration"] if i < len(script) else ""
            items.append((text, t0, dur))
            t0 += dur
            tts_chars += len(text)
            gen += int(sc.get("generated", 0))
        if not files:
            raise ValueError("no scene files")

        # Join scenes. Each scene clip already carries its own voice audio.
        lst = os.path.join(work, "concat.txt")
        with open(lst, "w") as f:
            for p in files:
                f.write(f"file '{p}'\n")
        joined = os.path.join(work, "joined.mp4")
        _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])

        vchain = ["[0:v]null[v0]"]
        last = "v0"
        cf = _color_filter(job.get("color_style", "normal"), job.get("colors", []))
        if cf:
            vchain.append(f"[{last}]{cf}[v1]")
            last = "v1"
        if job.get("subtitles", True):
            with open(os.path.join(work, "subs.ass"), "w", encoding="utf-8") as f:
                f.write(_build_ass(items, lang_cfg["font"]))
            vchain.append(f"[{last}]subtitles=subs.ass:fontsdir={FONT_DIR}[v2]")
            last = "v2"

        cmd = ["ffmpeg", "-y", "-i", "joined.mp4"]
        music_key = _pick_music(job.get("tone", "energetic")) if job.get("music", True) else None
        if music_key:
            s3.download_file(music_key, os.path.join(work, "music.mp3"))
            cmd += ["-stream_loop", "-1", "-i", "music.mp3"]
            achain = ("[0:a]asplit=2[vo][key];[1:a]volume=-18dB[bg];"
                      "[bg][key]sidechaincompress=threshold=0.03:ratio=8:attack=5:release=300[duck];"
                      "[vo][duck]amix=inputs=2:duration=first:dropout_transition=0,"
                      f"loudnorm=I={config.LUFS_TARGET}:TP=-1.5:LRA=11[aout]")
        else:
            achain = f"[0:a]loudnorm=I={config.LUFS_TARGET}:TP=-1.5:LRA=11[aout]"
        fc = ";".join(vchain + [achain])
        cmd += ["-filter_complex", fc, "-map", f"[{last}]", "-map", "[aout]",
                "-t", "60", "-c:v", "libx264", "-preset", "medium", "-crf", "23",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
                "-movflags", "+faststart", "final.mp4"]
        _run(cmd, cwd=work)

        final_path = os.path.join(work, "final.mp4")
        final_dur = _duration(final_path)
        video_key = f"{config.VIDEO_PREFIX}{job_id}.mp4"
        s3.upload_file(final_path, video_key, "video/mp4")
        db.update_job(job_id, status="RENDERED", stage="assemble", video_key=video_key,
                      duration_final=round(final_dur, 1), tts_chars=tts_chars,
                      generated_images=gen, updated_at=db.now_ts())
        return {"job_id": job_id, "video_key": video_key}
    finally:
        shutil.rmtree(work, ignore_errors=True)
