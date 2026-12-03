"""Raise the RMS of the alert tones while keeping each file's peak (FR-98).

Two stages, both working on the envelope (no per-cycle waveshaping):
 1. Envelope compression: gain(t) = (env(t) / env_max) ** (1/ratio - 1),
    capped at MAX_GAIN_DB. Lifts the decay tails.
 2. Look-ahead limiter: everything above (peak - limit_db) is held at that
    ceiling. The gain is the 3 ms minimum of the needed gain, smoothed over
    3 ms, so it never overshoots and stays slow against the tone itself.
Afterwards the file is scaled back to exactly its original peak, so the
headroom freed by the limiter becomes level for the whole sound.

Usage: compress.py <ratio> <limit_db> <in.wav> <out.wav>
"""
import sys
import wave

import numpy as np
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import butter, filtfilt, hilbert

MAX_GAIN_DB = 12.0      # stage 1 never lifts quiet parts by more than this
SMOOTH_HZ = 40.0        # stage 1 envelope low-pass
LIMIT_WIN_MS = 3.0      # stage 2 look-ahead / smoothing window
FADE_MS = 50.0          # fade-out, only if the file does not end in silence
SILENCE_DB = -60.0


def load(path):
    with wave.open(path, "rb") as w:
        assert w.getsampwidth() == 2 and w.getnchannels() == 1, path
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32768.0
    return sr, x


def save(path, sr, x):
    y = np.clip(np.round(x * 32768.0), -32768, 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(y.tobytes())


def envelope_compress(sr, x, ratio):
    if ratio <= 1.0:
        return x.copy()
    env = np.abs(hilbert(x))
    b, a = butter(2, SMOOTH_HZ / (sr / 2))
    pad = int(sr * 0.1)
    env_p = np.concatenate([np.full(pad, env[:16].max()), env, np.full(pad, env[-1])])
    env = np.maximum(filtfilt(b, a, env_p)[pad:-pad], 1e-9)
    rel = np.minimum(env / env.max(), 1.0)
    gain = np.minimum(rel ** (1.0 / ratio - 1.0), 10 ** (MAX_GAIN_DB / 20))
    return x * gain


def limit(sr, x, limit_db):
    if limit_db <= 0.0:
        return x.copy()
    ceiling = np.max(np.abs(x)) * 10 ** (-limit_db / 20)
    need = np.minimum(1.0, ceiling / np.maximum(np.abs(x), 1e-12))
    win = max(3, int(sr * LIMIT_WIN_MS / 1000) | 1)
    gain = uniform_filter1d(minimum_filter1d(need, win, mode="nearest"), win, mode="nearest")
    y = x * gain
    assert np.max(np.abs(y)) <= ceiling * 1.0001
    return y


def process(sr, x, ratio, limit_db):
    peak_in = np.max(np.abs(x))
    y = limit(sr, envelope_compress(sr, x, ratio), limit_db)
    faded = False
    if np.max(np.abs(x[-int(sr * 0.01):])) > 10 ** (SILENCE_DB / 20):
        n = int(sr * FADE_MS / 1000)
        y[-n:] *= 0.5 * (1 + np.cos(np.linspace(0, np.pi, n)))
        faded = True
    y *= peak_in / np.max(np.abs(y))
    return y, faded


if __name__ == "__main__":
    ratio, limit_db = float(sys.argv[1]), float(sys.argv[2])
    sr, x = load(sys.argv[3])
    y, faded = process(sr, x, ratio, limit_db)
    assert len(y) == len(x)
    save(sys.argv[4], sr, y)
    if faded:
        print(f"{sys.argv[3]}: did not end in silence, {FADE_MS:.0f} ms fade-out added")
