#!/usr/bin/env python3
"""Vertont ein Morgenlage-Skript (Markdown) mit Gemini TTS und schreibt eine MP3.

Aufruf: python3 tts.py skript.md ausgabe.mp3 [--voice Aoede] [--model gemini-3.8-flash-tts]
Schlüssel: Umgebungsvariable GEMINI_API_KEY (oder Datei aus GEMINI_API_KEY_FILE).
"""
import argparse, base64, json, os, re, subprocess, sys, tempfile, time, urllib.request, urllib.error

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
# Keine Regieanweisung im Text: das TTS-Modell würde sie mit vorlesen.


def api_key():
    k = os.environ.get("GEMINI_API_KEY")
    if not k and os.environ.get("GEMINI_API_KEY_FILE"):
        k = open(os.environ["GEMINI_API_KEY_FILE"]).read().strip()
    if not k:
        sys.exit("GEMINI_API_KEY fehlt")
    return k


def clean(md):
    md = md.split("\n---\n")[0]  # Quellenblock am Ende weglassen
    lines = []
    for line in md.splitlines():
        line = line.strip()
        if not line or line.startswith("# "):
            lines.append("")
            continue
        line = re.sub(r"^#+\s*", "", line)
        line = re.sub(r"[*_`]", "", line)
        lines.append(line)
    paras = [p.strip() for p in "\n".join(lines).split("\n\n") if p.strip()]
    return [" ".join(p.split("\n")) for p in paras]


def chunks(paras, limit=2200):
    out, cur = [], ""
    for p in paras:
        if cur and len(cur) + len(p) > limit:
            out.append(cur)
            cur = ""
        cur = (cur + "\n\n" + p).strip()
    if cur:
        out.append(cur)
    return out


def synth(text, voice, model, key, tries=5):
    body = {
        "contents": [{"parts": [{"text": text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}},
        },
    }
    req = urllib.request.Request(API.format(model=model), data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                d = json.load(r)
            part = d["candidates"][0]["content"]["parts"][0]["inlineData"]
            return base64.b64decode(part["data"]), part.get("mimeType", "")
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:300]
            print(f"HTTP {e.code}: {msg}", file=sys.stderr)
            if e.code not in (429, 500, 503) or i == tries - 1:
                raise
            time.sleep(20 * (i + 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("out")
    ap.add_argument("--voice", default="Aoede")
    ap.add_argument("--model", default="gemini-3.8-flash-tts")
    a = ap.parse_args()
    key = api_key()
    parts = chunks(clean(open(a.script, encoding="utf-8").read()))
    with tempfile.TemporaryDirectory() as tmp:
        files = []
        for n, t in enumerate(parts):
            audio, mime = synth(t, a.voice, a.model, key)
            src = os.path.join(tmp, f"{n:02d}.src")
            open(src, "wb").write(audio)
            if audio[:4] == b"RIFF" or "wav" in mime:
                inp = ["-i", src]  # WAV mit Header: ffmpeg liest ihn selbst
            else:
                rate = int(re.search(r"rate=(\d+)", mime).group(1)) if "rate=" in mime else 24000
                inp = ["-f", "s16le", "-ar", str(rate), "-ac", "1", "-i", src]
            f = os.path.join(tmp, f"{n:02d}.wav")
            # Stille an den Rändern kappen, weich ein-/ausblenden, dann saubere Pause anhängen
            af = ("silenceremove=start_periods=1:start_threshold=-50dB,areverse,"
                  "silenceremove=start_periods=1:start_threshold=-50dB,areverse,"
                  "afade=t=in:d=0.02,areverse,afade=t=in:d=0.04,areverse,apad=pad_dur=0.7")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *inp, "-af", af,
                            "-ar", "24000", "-ac", "1", f], check=True)
            files.append(f)
            print(f"Teil {n + 1}/{len(parts)} fertig", file=sys.stderr)
        lst = os.path.join(tmp, "list.txt")
        open(lst, "w").write("".join(f"file '{f}'\n" for f in files))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ac", "1", "-ar", "44100",
                        "-c:a", "libmp3lame", "-b:a", "64k", a.out], check=True)
    print(a.out)


if __name__ == "__main__":
    main()
