#!/usr/bin/env python3
"""
explainer-video · core/audio/tts_align.py
Free Neural TTS & Word/Sentence Timestamp Alignment:
1. Primary: edge-tts (zero API key, neural English, Portuguese & Chinese voices + exact boundary cues -> captions.json + .srt).
2. Optional: `--engine elevenlabs` (your own ELEVENLABS_API_KEY, billed per character, same cues).
3. Explicit `--offline` mode: macOS `say`, or a silent timing track elsewhere (tests & previews only).
If neural TTS fails, the script exits with an error. It never swaps in a silent track by itself.
"""

import argparse
import asyncio
import base64
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request


DEFAULT_VOICES = {
    "en": "en-US-ChristopherNeural",
    "en-female": "en-US-AriaNeural",
    "pt": "pt-BR-AntonioNeural",
    "pt-female": "pt-BR-FranciscaNeural",
    "zh": "zh-CN-YunxiNeural",
    "zh-female": "zh-CN-XiaoxiaoNeural",
}


SAY_VOICES = {"en": "Samantha", "pt": "Luciana", "zh": "Tingting"}


def resolve_voice(lang: str, voice: str = None) -> str:
    """Explicit voice wins. Regional tags (pt-BR, en_US, pt-BR-female) map to their language preset."""
    if voice:
        return voice
    parts = (lang or "en").lower().replace("_", "-").split("-")
    key = parts[0] + ("-female" if "female" in parts[1:] else "")
    if key not in DEFAULT_VOICES:
        raise ValueError(f"No default voice for lang '{lang}'. Use one of {', '.join(DEFAULT_VOICES)} or pass --voice.")
    return DEFAULT_VOICES[key]


def format_srt_time(sec: float) -> str:
    ms_total = max(0, int(round(sec * 1000)))
    hrs = ms_total // 3600000
    rem = ms_total % 3600000
    mins = rem // 60000
    rem %= 60000
    secs = rem // 1000
    ms = rem % 1000
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def write_srt(cues: list, srt_path: str):
    lines = []
    for idx, c in enumerate(cues, 1):
        lines.append(str(idx))
        lines.append(f"{format_srt_time(c['start'])} --> {format_srt_time(c['end'])}")
        lines.append(c["text"])
        lines.append("")
    os.makedirs(os.path.dirname(os.path.abspath(srt_path)), exist_ok=True)
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


async def synthesize_edge_tts(text: str, voice: str, rate: str, out_mp3: str):
    import edge_tts

    # aiohttp ignores HTTPS_PROXY for wss:// URLs, so pass it explicitly.
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or None
    communicate = edge_tts.Communicate(text, voice=voice, rate=rate, boundary="WordBoundary", proxy=proxy)
    words = []
    sentences = []
    with open(out_mp3, "wb") as audio_f:
        async for chunk in communicate.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                audio_f.write(chunk["data"])
            elif ctype == "WordBoundary":
                offset_s = chunk["offset"] / 10_000_000.0
                dur_s = chunk["duration"] / 10_000_000.0
                words.append({"text": chunk["text"], "start": round(offset_s, 3), "end": round(offset_s + dur_s, 3)})
            elif ctype == "SentenceBoundary":
                offset_s = chunk["offset"] / 10_000_000.0
                dur_s = chunk["duration"] / 10_000_000.0
                sentences.append({"text": chunk["text"], "start": round(offset_s, 3), "end": round(offset_s + dur_s, 3)})
    return words, sentences


ELEVENLABS_API = "https://api.elevenlabs.io"
ELEVENLABS_MODEL = "eleven_multilingual_v2"


def elevenlabs_request(path: str, body: dict = None) -> dict:
    """One attempt only: retrying a billed call could charge twice."""
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not key:
        raise ValueError("Set ELEVENLABS_API_KEY in the environment to use --engine elevenlabs.")
    req = urllib.request.Request(
        ELEVENLABS_API + path,
        data=json.dumps(body).encode("utf-8") if body is not None else None,
        headers={"xi-api-key": key, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as res:
            return json.load(res)
    except urllib.error.HTTPError as err:
        raise RuntimeError(f"HTTP {err.code}: {err.read().decode('utf-8', 'replace')[:400]}") from err


def characters_to_words(alignment: dict) -> list:
    words = []
    fresh = True
    for ch, start, end in zip(
        alignment["characters"],
        alignment["character_start_times_seconds"],
        alignment["character_end_times_seconds"],
    ):
        if ch.isspace():
            fresh = True
        elif fresh:
            words.append({"text": ch, "start": round(start, 3), "end": round(end, 3)})
            fresh = False
        else:
            words[-1]["text"] += ch
            words[-1]["end"] = round(end, 3)
    return words


def synthesize_elevenlabs(text: str, voice: str, model: str, out_mp3: str) -> list:
    """Paid audio is cached, so rendering the same narration again costs nothing."""
    speed = float(os.environ.get("ELEVENLABS_SPEED", "").strip() or 1)
    if not 0.7 <= speed <= 1.2:
        raise ValueError("ELEVENLABS_SPEED must be between 0.7 and 1.2.")
    request_key = [text, voice, model] + ([speed] if speed != 1 else [])
    digest = hashlib.sha256(json.dumps(request_key).encode("utf-8")).hexdigest()
    cache_root = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    cached = os.path.join(cache_root, "explainer-video", "elevenlabs", f"{digest}.json")
    if os.path.exists(cached):
        with open(cached, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = elevenlabs_request(
            f"/v1/text-to-speech/{urllib.parse.quote(voice, safe='')}/with-timestamps?output_format=mp3_44100_128",
            {"text": text, "model_id": model, **({"voice_settings": {"speed": speed}} if speed != 1 else {})},
        )
        if not data.get("audio_base64") or not data.get("alignment"):
            raise RuntimeError("ElevenLabs returned no audio or no timestamps")
        os.makedirs(os.path.dirname(cached), exist_ok=True)
        with open(cached + ".tmp", "w", encoding="utf-8") as f:
            json.dump({"audio_base64": data["audio_base64"], "alignment": data["alignment"]}, f)
        os.replace(cached + ".tmp", cached)
    with open(out_mp3, "wb") as f:
        f.write(base64.b64decode(data["audio_base64"]))
    return characters_to_words(data["alignment"])


def group_words_to_cues(words: list, max_words: int = 7) -> list:
    if not words:
        return []
    cues = []
    buf = []
    for w in words:
        buf.append(w)
        punct = w["text"].endswith((".", "!", "?", ",", ";", ":", "。", "！", "？"))
        if len(buf) >= max_words or (punct and len(buf) >= 3):
            cues.append({
                "start": buf[0]["start"],
                "end": max(buf[-1]["end"], round(buf[0]["start"] + 0.45, 3)),
                "text": " ".join(x["text"] for x in buf),
                "words": buf[:],
            })
            buf.clear()
    if buf:
        cues.append({
            "start": buf[0]["start"],
            "end": max(buf[-1]["end"], round(buf[0]["start"] + 0.45, 3)),
            "text": " ".join(x["text"] for x in buf),
            "words": buf[:],
        })
    return cues


def probe_duration(media_path: str) -> float:
    out = subprocess.check_output([
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        media_path,
    ], text=True).strip()
    return float(out)


def fallback_offline_tts(text: str, out_wav: str, lang: str) -> tuple:
    """Offline synthesis (only with --offline) using macOS `say` if available, else clean silence paced at natural WPM."""
    os.makedirs(os.path.dirname(os.path.abspath(out_wav)), exist_ok=True)
    clauses = [s.strip() for s in text.replace("。", ".").replace("！", "!").split(".") if s.strip()]
    if not clauses:
        clauses = [text.strip() or "Explainer video"]

    if platform.system().lower() == "darwin" and shutil.which("say"):
        with tempfile.NamedTemporaryFile(suffix=".aiff", delete=False) as tf:
            tmp_aiff = tf.name
        try:
            voice_arg = ["-v", SAY_VOICES.get(lang[:2].lower(), "Samantha")]
            subprocess.run(["say", *voice_arg, "-o", tmp_aiff, text], check=True)
            subprocess.run([
                "ffmpeg", "-y", "-i", tmp_aiff, "-ar", "48000", "-ac", "2", out_wav
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            dur = probe_duration(out_wav)
        finally:
            if os.path.exists(tmp_aiff):
                os.unlink(tmp_aiff)
    else:
        # Pure deterministic silent timing track (155 WPM)
        word_count = max(4, len(text.split()))
        dur = max(2.5, word_count / 2.6)
        subprocess.run([
            "ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo:d={dur:.2f}", out_wav
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    total_chars = sum(len(c) for c in clauses) or 1
    cursor = 0.08
    cues = []
    usable = max(1.0, dur - 0.2)
    for cl in clauses:
        seg_d = usable * (len(cl) / total_chars)
        cues.append({
            "start": round(cursor, 3),
            "end": round(cursor + seg_d - 0.04, 3),
            "text": cl,
        })
        cursor += seg_d
    return dur, cues


def generate_voiceover(text: str, out_wav: str, out_json: str = None, out_srt: str = None, lang: str = "en", voice: str = None, rate: str = "+0%", force_offline: bool = False, engine: str = "edge", model: str = ELEVENLABS_MODEL) -> dict:
    if engine == "elevenlabs" and not force_offline:
        chosen_voice = voice or os.environ.get("ELEVENLABS_VOICE_ID", "").strip()
        if not chosen_voice:
            raise ValueError("ElevenLabs needs a voice ID: pass --voice or set ELEVENLABS_VOICE_ID (see --list-voices).")
        if rate != "+0%":
            raise ValueError("--rate works only with the edge engine.")
    else:
        chosen_voice = resolve_voice(lang, voice)
    os.makedirs(os.path.dirname(os.path.abspath(out_wav)), exist_ok=True)

    engine_used = "elevenlabs" if engine == "elevenlabs" else "edge-tts"
    cues = []
    words = []

    if not force_offline:
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tf:
            tmp_mp3 = tf.name
        try:
            if engine == "elevenlabs":
                words, sentences = synthesize_elevenlabs(text, chosen_voice, model, tmp_mp3), []
            else:
                words, sentences = asyncio.run(synthesize_edge_tts(text, chosen_voice, rate, tmp_mp3))
            if os.path.getsize(tmp_mp3) > 512:
                subprocess.run([
                    "ffmpeg", "-y", "-i", tmp_mp3, "-ar", "48000", "-ac", "2", out_wav
                ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                dur = probe_duration(out_wav)
                cues = group_words_to_cues(words) if words else sentences
            else:
                raise RuntimeError("Empty audio stream")
        except Exception as err:
            raise RuntimeError(
                f"Neural TTS failed for voice '{chosen_voice}': {type(err).__name__}: {err}. "
                "No voiceover was created. "
                + ("Check the API key, credits and voice ID." if engine == "elevenlabs" else "Check the network and that edge-tts is installed.")
            ) from err
        finally:
            if os.path.exists(tmp_mp3):
                os.unlink(tmp_mp3)
    else:
        engine_used = "offline-fallback"
        dur, cues = fallback_offline_tts(text, out_wav, lang)

    payload = {
        "engine": engine_used,
        "voice": chosen_voice,
        "duration": round(dur, 3),
        "cues": cues,
        "words": words,
    }
    if out_json:
        with open(out_json, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
    if out_srt and cues:
        write_srt(cues, out_srt)
    return payload


def main():
    p = argparse.ArgumentParser(description="Generate neural TTS voiceover + word-aligned captions")
    p.add_argument("--text", help="Narration script text")
    p.add_argument("--script-file", help="Path to text file containing narration")
    p.add_argument("--lang", default="en", help="Language preset: en, en-female, pt, pt-female, zh, zh-female")
    p.add_argument("--engine", choices=["edge", "elevenlabs"], default="edge", help="edge (free) or elevenlabs (paid)")
    p.add_argument("--voice", default=None, help="Explicit edge-tts voice name or ElevenLabs voice ID")
    p.add_argument("--model", default=ELEVENLABS_MODEL, help="ElevenLabs model ID")
    p.add_argument("--list-voices", action="store_true", help="List the voices in your ElevenLabs account and exit")
    p.add_argument("--rate", default="+0%", help="Speech rate adjustment, e.g. +5%%")
    p.add_argument("--offline", action="store_true", help="Skip neural TTS: macOS say, or a SILENT timing track on other systems")
    p.add_argument("--out-wav", help="Output 48kHz stereo WAV path")
    p.add_argument("--out-json", default=None, help="Output aligned captions JSON path")
    p.add_argument("--out-srt", default=None, help="Output SRT subtitle path")
    args = p.parse_args()

    if args.list_voices:
        try:
            for v in elevenlabs_request("/v1/voices")["voices"]:
                labels = ", ".join(str(x) for x in (v.get("labels") or {}).values())
                print(f"{v['voice_id']}  {v['name']}  [{labels}]")
        except (RuntimeError, ValueError, OSError) as err:
            sys.exit(f"[tts_align] {err}")
        return
    if not args.out_wav:
        p.error("--out-wav is required")

    text = args.text
    if args.script_file:
        with open(args.script_file, "r", encoding="utf-8") as f:
            text = f.read().strip()
    if not text:
        raise SystemExit("Provide --text or --script-file")

    try:
        res = generate_voiceover(
            text=text,
            out_wav=args.out_wav,
            out_json=args.out_json,
            out_srt=args.out_srt,
            lang=args.lang,
            voice=args.voice,
            rate=args.rate,
            force_offline=args.offline,
            engine=args.engine,
            model=args.model,
        )
    except (RuntimeError, ValueError) as err:
        sys.exit(f"[tts_align] {err}")
    print(json.dumps({"ok": True, "engine": res["engine"], "duration": res["duration"], "cues": len(res["cues"])}))


if __name__ == "__main__":
    main()
