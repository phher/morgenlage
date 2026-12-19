#!/usr/bin/env python3
"""Erzeugt drei selbst synthetisierte Intro-Jingles (keine fremden Samples, lizenzfrei)."""
import os, subprocess, sys
import numpy as np

SR = 44100
OUT = sys.argv[1] if len(sys.argv) > 1 else "jingles"


def note(f):  # MIDI -> Hz
    return 440.0 * 2 ** ((f - 69) / 12)


def env(n, a=0.005, d=1.2):
    t = np.arange(n) / SR
    e = np.minimum(t / a, 1.0) * np.exp(-t / d)
    return e


def bell(freq, dur, d=1.0, bright=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * freq * t) + 0.35 * bright * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / (d * 0.4))
         + 0.15 * bright * np.sin(2 * np.pi * freq * 3.01 * t) * np.exp(-t / (d * 0.25)))
    s = s * env(n, 0.004, d)
    r = min(n, int(0.3 * SR))
    s[-r:] *= np.linspace(1, 0, r)  # sanft ausklingen, kein Knacken am Notenende
    return s


def pad(freqs, dur, attack=1.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for f in freqs:
        for det in (-0.15, 0.0, 0.15):
            s += np.sin(2 * np.pi * (f + det) * t + np.sin(2 * np.pi * 0.3 * t))
    e = np.minimum(t / attack, 1.0) * np.minimum((dur - t) / 1.0, 1.0)
    return s / (len(freqs) * 3) * np.clip(e, 0, 1)


def place(buf, sig, at):
    i = int(at * SR)
    buf[i:i + len(sig)] += sig[: len(buf) - i]


def reverb(x, mix=0.25):
    y = x.copy()
    for delay, g in ((0.029, 0.5), (0.041, 0.42), (0.053, 0.35), (0.071, 0.3), (0.113, 0.22), (0.167, 0.15)):
        k = int(delay * SR)
        for rep in range(1, 5):
            sh = k * rep
            if sh < len(x):
                y[sh:] += x[:-sh] * (g ** rep) * mix
    return y


def finish(x, name):
    x = reverb(x)
    fade = int(0.4 * SR)
    x[-fade:] *= np.linspace(1, 0, fade)
    x = x / np.max(np.abs(x)) * 0.8
    pcm = (x * 32767).astype("<i2").tobytes()
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".wav")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    path], input=pcm, check=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", path, "-c:a", "libmp3lame", "-b:a", "128k",
                    os.path.join(OUT, name + ".mp3")], check=True)
    print(path)


# 1) Sonnenaufgang: aufsteigendes Glocken-Arpeggio in D-Dur über weichem Pad
x = np.zeros(int(5.0 * SR))
place(x, 0.5 * pad([note(50), note(57), note(62), note(66)], 5.0, 1.5), 0)
for i, m in enumerate([62, 66, 69, 74, 78, 81]):
    place(x, 0.55 * bell(note(m), 3.5, 1.4), 0.35 + i * 0.32)
finish(x, "jingle-1-sonnenaufgang")

# 2) Nachrichten-Puls: tickender Puls, dann markante Drei-Ton-Signatur
x = np.zeros(int(4.5 * SR))
for i in range(12):
    tick = bell(note(86), 0.15, 0.03, 0.2) * (0.25 if i % 4 else 0.4)
    place(x, tick, i * 0.18)
place(x, 0.35 * pad([note(45), note(52)], 4.0, 0.8), 0.2)
for at, m in ((2.2, 69), (2.45, 76), (2.7, 81)):
    place(x, 0.7 * bell(note(m), 2.0, 0.9, 1.3), at)
finish(x, "jingle-2-nachrichtenpuls")

# 3) Warmer Morgen: Akkordschwelle in F-Dur, zwei sanfte Glockentöne
x = np.zeros(int(5.5 * SR))
place(x, 0.7 * pad([note(53), note(60), note(65), note(69), note(72)], 5.5, 2.0), 0)
place(x, 0.5 * bell(note(77), 3.0, 1.6, 0.6), 2.0)
place(x, 0.5 * bell(note(84), 3.0, 1.6, 0.6), 2.6)
finish(x, "jingle-3-warmer-morgen")
