#!/usr/bin/env python3
"""Drei moderne, technische Intro-Jingles, vollständig selbst synthetisiert (lizenzfrei)."""
import math, os, subprocess, sys
import numpy as np

SR = 44100
OUT = sys.argv[1] if len(sys.argv) > 1 else "jingles"
BPM = 124
BEAT = 60 / BPM
rng = np.random.default_rng(7)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def buf(sec):
    return np.zeros(int(sec * SR))


def place(b, s, at, gain=1.0):
    i = int(at * SR)
    if i >= len(b):
        return
    n = min(len(s), len(b) - i)
    b[i:i + n] += s[:n] * gain


def tail(s, r=0.01):
    k = min(len(s), int(r * SR))
    s[-k:] *= np.linspace(1, 0, k)
    s[:min(len(s), 64)] *= np.linspace(0, 1, min(len(s), 64))
    return s


def lowpass(x, cutoff, q=0.9):
    """Zustandsvariabler Tiefpass; cutoff als Zahl oder Array (Hz) für Filterfahrten."""
    cut = np.broadcast_to(np.asarray(cutoff, dtype=float), x.shape)
    f = 2 * np.sin(np.pi * np.minimum(cut, SR / 6) / SR)
    damp = 1 / q
    low = band = 0.0
    y = np.empty_like(x)
    for i in range(len(x)):
        low += f[i] * band
        high = x[i] - low - damp * band
        band += f[i] * high
        y[i] = low
    return y


def saw(freq, sec, detune=0.0):
    t = np.arange(int(sec * SR)) / SR
    out = np.zeros_like(t)
    for d in (-detune, 0, detune):
        out += 2 * ((t * freq * (1 + d)) % 1.0) - 1
    return out / 3


def square(freq, sec):
    t = np.arange(int(sec * SR)) / SR
    return np.sign(np.sin(2 * np.pi * freq * t))


def kick(sec=0.45):
    t = np.arange(int(sec * SR)) / SR
    f = 45 + 110 * np.exp(-t / 0.03)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return tail(np.sin(ph) * np.exp(-t / 0.16) + 0.3 * np.exp(-t / 0.004) * rng.standard_normal(len(t)) * 0.2)


def hat(sec=0.06, open_=False):
    n = int((0.22 if open_ else sec) * SR)
    t = np.arange(n) / SR
    x = rng.standard_normal(n)
    x = x - lowpass(x, 7000)  # Hochpass
    return tail(x * np.exp(-t / (0.08 if open_ else 0.018)) * 0.5)


def clap():
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    x = rng.standard_normal(n)
    x = lowpass(x, 3000) - lowpass(x, 900)
    e = np.exp(-t / 0.06) * (1 + 0.6 * ((t % 0.011) < 0.004) * (t < 0.035))
    return tail(x * e * 2.2)


def sub(freq, sec):
    t = np.arange(int(sec * SR)) / SR
    return tail(np.sin(2 * np.pi * freq * t) * np.minimum(t / 0.01, 1) * np.exp(-t / (sec * 0.8)), 0.05)


def pluck(m, sec=0.22, cut=2500):
    s = saw(hz(m), sec, 0.004) * np.exp(-np.arange(int(sec * SR)) / SR / 0.09)
    t = np.arange(len(s)) / SR
    return tail(lowpass(s, cut * np.exp(-t / 0.08) + 300, 1.4), 0.02)


def stab(ms, sec=1.6, cut=3500):
    s = sum(saw(hz(m), sec, 0.006) for m in ms) / len(ms)
    t = np.arange(len(s)) / SR
    s = lowpass(s, cut * np.exp(-t / 0.35) + 400, 1.1) * np.exp(-t / 0.7)
    return tail(s, 0.2)


def riser(sec, lo=400, hi=9000):
    n = int(sec * SR)
    t = np.arange(n) / SR
    x = rng.standard_normal(n)
    cut = lo * (hi / lo) ** (t / sec)
    return tail(lowpass(x, cut, 2.5) * (t / sec) ** 2 * 0.6)


def blip(freq, sec=0.07):
    t = np.arange(int(sec * SR)) / SR
    return tail(np.sin(2 * np.pi * freq * t + 3 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-t / 0.02))
                * np.exp(-t / 0.025))


def impact():
    s = kick(1.2) * 1.2
    n = int(1.2 * SR)
    t = np.arange(n) / SR
    x = lowpass(rng.standard_normal(n), 1200 * np.exp(-t / 0.2) + 80)
    return tail(s + x * np.exp(-t / 0.3) * 0.5, 0.2)


def echo(x, delay, fb=0.35, mix=0.3):
    y = x.copy()
    k = int(delay * SR)
    for r in range(1, 5):
        if k * r < len(x):
            y[k * r:] += x[:-k * r] * (fb ** r) * mix
    return y


def finish(x, name):
    fade = int(0.3 * SR)
    x[-fade:] *= np.linspace(1, 0, fade)
    x = np.tanh(x / np.max(np.abs(x)) * 1.3) / np.tanh(1.3) * 0.85  # leichte Sättigung, kein Clipping
    pcm = (x * 32767).astype("<i2").tobytes()
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".wav")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    path], input=pcm, check=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", path, "-c:a", "libmp3lame", "-b:a", "128k",
                    os.path.join(OUT, name + ".mp3")], check=True)
    print(path)


# A) "Puls": Vier-Viertel-Kick, Hi-Hats, Sägezahn-Arpeggio mit sich öffnendem Filter, Akkord-Stab
x = buf(8 * BEAT + 1.8)
for b in range(8):
    place(x, kick(), b * BEAT, 0.9)
    place(x, hat(), b * BEAT + BEAT / 2, 0.35)
    place(x, sub(hz(33), BEAT * 0.9), b * BEAT, 0.35)
arp = [57, 64, 69, 72, 76, 72, 69, 64]
for i in range(16):
    place(x, pluck(arp[i % 8] , 0.2, 800 + 4500 * i / 15), i * BEAT / 2, 0.45)
place(x, riser(4 * BEAT, 300, 8000), 4 * BEAT, 0.35)
place(x, impact(), 8 * BEAT, 0.8)
place(x, echo(stab([57, 64, 69, 72, 76]), BEAT * 0.75), 8 * BEAT, 0.7)
finish(x, "modern-1-puls")

# B) "Daten": schnelle digitale Blips, Rauschfahrt, tiefer Aufschlag mit Signaturton
x = buf(4.6)
seq = [2093, 1568, 2637, 1760, 3136, 2093, 2349, 1568, 2637, 3520, 2093, 2794]
for i, f in enumerate(seq * 2):
    place(x, blip(f), 0.05 + i * 0.085, 0.25 + 0.2 * (i / 24))
place(x, riser(2.1, 200, 9000), 0.05, 0.3)
place(x, impact(), 2.15, 1.0)
place(x, sub(hz(28), 2.0), 2.15, 0.5)
sig = sum(np.sin(2 * np.pi * hz(m) * np.arange(int(2.2 * SR)) / SR) for m in (69, 76, 81)) / 3
t = np.arange(len(sig)) / SR
place(x, echo(tail(sig * np.exp(-t / 0.6) * np.minimum(t / 0.005, 1), 0.2), 0.18), 2.15, 0.45)
finish(x, "modern-2-daten")

# C) "Antrieb": minimaler Tech-Groove mit Bass-Sequenz, Claps und Filterfahrt, endet auf zwei Akkorden
x = buf(8 * BEAT + 2.0)
bass = [33, 33, 45, 33, 36, 33, 45, 38]
cut = np.linspace(250, 3000, int(8 * BEAT * SR))
line = buf(8 * BEAT)
for i in range(16):
    s = saw(hz(bass[i % 8]), BEAT / 2 * 0.85, 0.003)
    place(line, tail(s, 0.01), i * BEAT / 2)
place(x, lowpass(line, cut, 1.6), 0, 0.6)
for b in range(8):
    place(x, kick(), b * BEAT, 0.85)
    if b % 2 == 1:
        place(x, clap(), b * BEAT, 0.4)
    for h in range(2):
        place(x, hat(), b * BEAT + BEAT / 4 + h * BEAT / 2, 0.22)
place(x, riser(2 * BEAT, 500, 9000), 6 * BEAT, 0.35)
place(x, stab([45, 52, 57, 60, 64], 0.9), 8 * BEAT, 0.7)
place(x, impact(), 8 * BEAT, 0.6)
place(x, echo(stab([43, 50, 55, 59, 62], 1.6), BEAT * 0.5), 8 * BEAT + BEAT * 1.5, 0.65)
finish(x, "modern-3-antrieb")


# C2) "Antrieb kurz": nur der Schlussteil, ein Takt Groove mit offenem Filter, dann die zwei Akkorde
def antrieb_kurz(beats, name, fade_in=False, bpm=BPM):
    beat = 60 / bpm
    x = buf(beats * beat + 2.0)
    line = buf(beats * beat)
    for i in range(beats * 2):
        place(line, tail(saw(hz(bass[i % 8]), beat / 2 * 0.85, 0.003), 0.01), i * beat / 2)
    place(x, lowpass(line, np.linspace(1800, 3200, len(line)), 1.6), 0, 0.6)
    for b in range(beats):
        place(x, kick(), b * beat, 0.85)
        if b % 2 == 1:
            place(x, clap(), b * beat, 0.4)
        for h in range(2):
            place(x, hat(), b * beat + beat / 4 + h * beat / 2, 0.22)
    place(x, riser(beats * beat, 900, 9000), 0, 0.3)
    if fade_in:  # Groove langsam einblenden (leise -> voll), Akkorde danach in voller Lautstärke
        n = int(beats * beat * SR)
        x[:n] *= np.linspace(0, 1, n) ** 2
    place(x, stab([45, 52, 57, 60, 64], 0.9), beats * beat, 0.7)
    place(x, impact(), beats * beat, 0.6)
    place(x, echo(stab([43, 50, 55, 59, 62], 1.6), beat * 0.5), beats * beat + beat * 1.5, 0.65)
    finish(x, name)


antrieb_kurz(4, "modern-3b-antrieb-kurz")
antrieb_kurz(2, "modern-3c-antrieb-extrakurz")
antrieb_kurz(4, "modern-3d-antrieb-einblenden", fade_in=True)
antrieb_kurz(4, "modern-3e-antrieb-110bpm", fade_in=True, bpm=110)


# Outro passend zu "Antrieb" (110 BPM): Akkorde zuerst, dann Groove mit sich schließendem Filter, ausblenden
def antrieb_outro(name, bpm=110, beats=6):
    beat = 60 / bpm
    x = buf(beats * beat + 2.2)
    place(x, stab([45, 52, 57, 60, 64], 0.9), 0, 0.7)
    place(x, impact(), 0, 0.5)
    place(x, echo(stab([43, 50, 55, 59, 62], 1.6), beat * 0.5), beat * 1.5, 0.65)
    start = beat * 2
    line = buf(beats * beat)
    for i in range(beats * 2):
        place(line, tail(saw(hz(bass[i % 8]), beat / 2 * 0.85, 0.003), 0.01), i * beat / 2)
    grv = buf(beats * beat)
    place(grv, lowpass(line, np.linspace(3000, 250, len(line)), 1.6), 0, 0.6)
    for b in range(beats):
        place(grv, kick(), b * beat, 0.85)
        if b % 2 == 1:
            place(grv, clap(), b * beat, 0.4)
        for h in range(2):
            place(grv, hat(), b * beat + beat / 4 + h * beat / 2, 0.22)
    grv *= np.linspace(1, 0, len(grv)) ** 1.5  # langsam ausblenden
    place(x, grv, start, 0.8)
    finish(x, name)


antrieb_outro("modern-outro-antrieb-110bpm")


# Outro v2: Groove läuft vom ersten Moment mit und wird nur langsamer (110 -> 62 BPM), kein Tempo-Sprung
def antrieb_outro_ritardando(name, bpm0=110, bpm1=62, beats=7, tail_s=2.4, stab2=2.0):
    # Startzeit jedes Halbschlags bei stetig fallendem Tempo
    times, t = [], 0.0
    for i in range(beats * 2 + 1):
        times.append(t)
        frac = i / (beats * 2)
        t += 60 / (bpm0 + (bpm1 - bpm0) * frac) / 2
    total = times[-1]
    x = buf(total + tail_s)
    line = buf(total + 1.0)
    for i in range(beats * 2):
        dur = (times[i + 1] - times[i]) * 0.85
        place(line, tail(saw(hz(bass[i % 8]), dur, 0.003), 0.01), times[i])
    grv = buf(total + 1.0)
    place(grv, lowpass(line, np.linspace(3000, 220, len(line)), 1.6), 0, 0.6)
    for b in range(beats):
        tb = times[2 * b]
        place(grv, kick(), tb, 0.85)
        if b % 2 == 1:
            place(grv, clap(), tb, 0.4)
        place(grv, hat(), tb + (times[2 * b + 1] - tb) / 2, 0.22)
        place(grv, hat(), times[2 * b + 1] + (times[2 * b + 1] - tb) / 2, 0.22)
    grv *= np.clip(np.linspace(1.15, 0, len(grv)), 0, 1) ** 1.5
    place(x, grv, 0, 0.8)
    place(x, stab([45, 52, 57, 60, 64], 0.9), 0, 0.7)
    place(x, impact(), 0, 0.5)
    place(x, echo(stab([43, 50, 55, 59, 62], stab2), times[3]), times[3], 0.65)
    finish(x, name)


antrieb_outro_ritardando("modern-outro2-antrieb-langsamer")
antrieb_outro_ritardando("modern-outro3-antrieb-kurz", bpm1=72, beats=4, tail_s=0.9, stab2=1.6)
