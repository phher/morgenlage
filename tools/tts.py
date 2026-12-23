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
        if line.startswith("##"):
            # Themenwechsel: Überschrift nicht vorlesen, sondern eine längere Pause setzen
            lines += ["", "<long pause>", ""]
            continue
        line = re.sub(r"[*_`]", "", line)
        # Dezimalzahlen: "einer/eine Komma ..." -> "eins Komma ..." (so spricht man es)
        line = re.sub(r"\b[Ee]ine[rnms]? Komma\b", "eins Komma", line)
        lines.append(line)
    paras = [p.strip() for p in "\n".join(lines).split("\n\n") if p.strip()]
    while paras and paras[0] == "<long pause>":
        paras.pop(0)
    return [" ".join(p.split("\n")) for p in paras]


MAX_PART = 5200  # Zeichen pro Aufruf (ca. 5 Min. Audio); längere Ausgaben bekommen gegen Ende Störgeräusche


def chunks(paras, limit=MAX_PART):
    """Teilt nur an Themenwechseln (<long pause>), damit ein Wechsel der Klangfarbe nie mitten im Thema liegt.
    Ein Abschnitt, der allein länger als limit ist, bleibt ganz."""
    sections, cur = [], []
    for p in paras:
        if p == "<long pause>" and cur:
            sections.append(cur)
            cur = []
            continue
        cur.append(p)
    if cur:
        sections.append(cur)
    total = sum(len(p) for sec in sections for p in sec)
    n = max(1, -(-total // limit))  # Anzahl Teile
    target = total / n
    out, buf, size = [], [], 0
    for sec in sections:
        l = sum(len(p) for p in sec)
        if buf and (size + l > limit or (size >= target * 0.8 and len(out) < n - 1)):
            out.append(buf)
            buf, size = [], 0
        if buf:
            buf.append("<long pause>")
        buf += sec
        size += l
    if buf:
        out.append(buf)
    return ["\n\n".join(b) for b in out]


FALLBACK_MODELS = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts", "gemini-3.1-flash-tts-preview",
                   "gemini-2.5-flash-preview-tts"]


class DailyQuota(Exception):
    pass


def synth_any(text, voice, model, key):
    """Wie synth, weicht aber bei erschöpftem Tageskontingent auf das nächste Modell aus."""
    models = [model] + [m for m in FALLBACK_MODELS if m != model]
    for m in models:
        try:
            return synth(text, voice, m, key)
        except DailyQuota:
            print(f"Tageskontingent für {m} erschöpft, versuche nächstes Modell", file=sys.stderr)
    raise SystemExit("Alle TTS-Modelle haben ihr Tageskontingent erreicht")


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
            msg = e.read().decode()
            print(f"HTTP {e.code}: {msg[:300]}", file=sys.stderr)
            if e.code == 429 and "PerDay" in msg:
                raise DailyQuota(model)
            if e.code not in (429, 500, 503) or i == tries - 1:
                raise
            time.sleep(20 * (i + 1))


PART_GAP = 1.3  # Sekunden Stille zwischen getrennt erzeugten Teilen (wie <long pause>)


def prepare(audio, mime, tmp, n):
    """Rohantwort in eine saubere WAV mit weichen Rändern und kurzer Pause umwandeln."""
    src = os.path.join(tmp, f"{n:02d}.src")
    open(src, "wb").write(audio)
    if audio[:4] == b"RIFF" or "wav" in mime:
        inp = ["-i", src]  # WAV mit Header: ffmpeg liest ihn selbst (nie als Rohdaten, sonst Rauschen)
    else:
        rate = int(re.search(r"rate=(\d+)", mime).group(1)) if "rate=" in mime else 24000
        inp = ["-f", "s16le", "-ar", str(rate), "-ac", "1", "-i", src]
    f = os.path.join(tmp, f"{n:02d}.wav")
    af = ("silenceremove=start_periods=1:start_threshold=-50dB,areverse,"
          "silenceremove=start_periods=1:start_threshold=-50dB,areverse,"
          "afade=t=in:d=0.02,areverse,afade=t=in:d=0.04,areverse,"
          "loudnorm=I=-18:TP=-2:LRA=7,apad=pad_dur=0.7")  # jeder Teil auf gleichen Pegel
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *inp, "-af", af, "-ar", "24000", "-ac", "1", f],
                   check=True)
    return f


def asset_path(key):
    """Jingle aus config.json ("intro"/"outro"), relativ zum Repository; leer = keiner."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try:
        rel = json.load(open(os.path.join(root, "config.json"), encoding="utf-8")).get(key, "")
    except FileNotFoundError:
        return ""
    return os.path.join(root, rel) if rel else ""


def intro_path():
    return asset_path("intro")


def max_momentary(path):
    """Lautester Moment (EBU R128, 400 ms) einer Datei in LUFS."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=metadata=1,"
                        "ametadata=print:key=lavfi.r128.M", "-f", "null", "-"], capture_output=True, text=True)
    vals = [float(v) for v in re.findall(r"lavfi\.r128\.M=(-?[\d.]+)", r.stderr)]
    return max(vals) if vals else -20.0


TEMPO = 0.93  # Sprechtempo (1.0 = Original); Philipp wünscht etwas langsamer
INTRO_PEAK = -21.0  # lautester Moment des Jingles; Stimme liegt bei ca. -17,5, Intro also hörbar leiser


def render(files, out, tmp, intro=""):
    """Zusammenfügen, Lautstärke über die ganze Folge angleichen, optional Jingle davor, MP3 schreiben."""
    lst = os.path.join(tmp, "list.txt")
    gap = os.path.join(tmp, "gap.wav")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                    "-t", str(PART_GAP), gap], check=True)
    seq = []
    for i, f in enumerate(files):
        seq += ([gap] if i else []) + [f]
    open(lst, "w").write("".join(f"file '{f}'\n" for f in seq))
    voice = os.path.join(tmp, "voice.wav")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                    "-af", f"atempo={TEMPO},dynaudnorm=f=400:g=41:m=3:p=0.9,loudnorm=I=-16:TP=-1.5:LRA=7",
                    "-ac", "1", "-ar", "44100", voice], check=True)
    inputs, labels, fc = [], [], ""
    k = 0
    if intro and os.path.exists(intro):
        # Jingle leiser als die Stimme (am lautesten Moment gemessen), dann 0,5 s Pause
        inputs += ["-i", intro]
        fc += (f"[{k}:a]aresample=44100,aformat=channel_layouts=mono,"
               f"volume={INTRO_PEAK - max_momentary(intro):.1f}dB,apad=pad_dur=0.5[a{k}];")
        labels.append(f"[a{k}]"); k += 1
    inputs += ["-i", voice]
    fc += f"[{k}:a]aformat=channel_layouts=mono[a{k}];"
    labels.append(f"[a{k}]"); k += 1
    outro = asset_path("outro") if intro is not None else ""
    if outro and os.path.exists(outro):
        # Outro direkt nach der kurzen Pause am Ende der Stimme (ca. 0,7 s), gleicher Pegel wie das Intro
        fc += (f"[{k}:a]aresample=44100,aformat=channel_layouts=mono,"
               f"volume={INTRO_PEAK - max_momentary(outro):.1f}dB[a{k}];")
        inputs += ["-i", outro]
        labels.append(f"[a{k}]"); k += 1
    fc += "".join(labels) + f"concat=n={len(labels)}:v=0:a=1[o]"
    cmd = ["ffmpeg", "-loglevel", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[o]"]
    subprocess.run(cmd + ["-ac", "1", "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "64k", out], check=True)


def seconds(audio):
    return (len(audio) - 44) / 48000 if audio[:4] == b"RIFF" else len(audio) / 48000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("out")
    ap.add_argument("--voice", default="Aoede")
    ap.add_argument("--model", default="gemini-3.8-flash-tts")
    ap.add_argument("--from-audio", help="vorhandene Rohantwort (WAV) statt API-Aufruf verwenden")
    a = ap.parse_args()
    paras = clean(open(a.script, encoding="utf-8").read())
    with tempfile.TemporaryDirectory() as tmp:
        if a.from_audio:
            render([prepare(open(a.from_audio, "rb").read(), "audio/wav", tmp, 0)], a.out, tmp, intro_path())
            print(a.out)
            return
        key = api_key()
        parts = chunks(paras)
        results = [synth_any(t, a.voice, a.model, key) for t in parts[:1]]
        # Eine Antwort für das ganze Skript ist das Ziel (gleichmäßiger Klang).
        # Ist sie deutlich zu kurz, wurde sie abgeschnitten: dann in zwei Hälften erzeugen.
        if len(parts) == 1 and seconds(results[0][0]) < len(parts[0]) / 17.3 * 0.85:
            print(f"Audio zu kurz ({seconds(results[0][0]):.0f}s), teile in zwei Aufrufe", file=sys.stderr)
            parts = chunks(paras, limit=len(parts[0]) // 2 + 500)
            results = []
        results += [synth_any(t, a.voice, a.model, key) for t in parts[len(results):]]
        files = [prepare(audio, mime, tmp, n) for n, (audio, mime) in enumerate(results)]
        print(f"{len(files)} Teil(e) vertont", file=sys.stderr)
        render(files, a.out, tmp, intro_path())
    print(a.out)


if __name__ == "__main__":
    main()
