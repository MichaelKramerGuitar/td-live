import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
import attacks as at  # noqa: E402

SR = 44100


def pluck(f, dur, amp=0.3, click=True, rng=np.random.default_rng(1)):
    t = np.arange(int(dur * SR)) / SR
    tone = sum(np.sin(2 * np.pi * f * k * t) / k for k in (1, 2, 3)) * np.exp(-t / 0.5)
    if click:                                           # the pick: a short burst of noise
        n = int(0.004 * SR)
        tone[:n] += rng.normal(0, 1.5, n) * np.linspace(1, 0, n)
    return (amp * tone).astype(np.float32)


def run(signal, chunk=1470, **kw):
    d = at.Attacks(rate=SR, **kw)
    hits = []
    for i in range(0, len(signal), chunk):
        hits += d.feed(signal[i:i + chunk])
    return d, hits


def test_eighth_notes_each_count_once():
    notes = [196.0, 220.0, 246.9, 261.6, 293.7, 329.6, 349.2, 392.0] * 2
    sig = np.concatenate([np.zeros(SR // 4, np.float32)] + [pluck(f, 0.1875) for f in notes])   # 8ths at 160 bpm
    _, hits = run(sig)
    assert len(hits) == len(notes)
    starts = [0.25 + 0.1875 * k for k in range(len(notes))]
    assert all(abs(h[0] - s) < 0.02 for h, s in zip(hits, starts))


def test_slide_is_not_a_new_attack():
    t = np.arange(int(0.8 * SR)) / SR
    f = np.where(t < 0.4, 220.0, 220.0 + (t - 0.4) * 60)       # one pick, then the pitch slides
    tone = (0.3 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.8)).astype(np.float32)
    n = int(0.004 * SR)
    tone[:n] += np.random.default_rng(2).normal(0, 0.45, n).astype(np.float32) * np.linspace(1, 0, n).astype(np.float32)
    _, hits = run(np.concatenate([np.zeros(SR // 4, np.float32), tone]))
    assert len(hits) == 1


def test_quiet_noise_is_gated():
    noise = np.random.default_rng(3).normal(0, 10 ** (-60 / 20), SR).astype(np.float32)
    _, hits = run(noise)
    assert hits == []


def test_envelope_phases():
    sig = np.concatenate([np.zeros(SR // 4, np.float32), pluck(220.0, 1.5), np.zeros(SR, np.float32)])
    d = at.Attacks(rate=SR)
    phases = []
    for i in range(0, len(sig), 1470):
        d.feed(sig[i:i + 1470])
        phases.append(d.phase)
    seq = [p for k, p in enumerate(phases) if k == 0 or p != phases[k - 1]]
    assert seq == ['silent', 'attack', 'sustain', 'release', 'silent']


def snap_pluck(f, dur, snap_at=0.09, snap=0.6, rng=np.random.default_rng(4)):
    """A pluck whose string snaps back (or buzzes) a little later: a second, weaker click, no new loudness."""
    x = pluck(f, dur)
    k = int(snap_at * SR)
    n = int(0.003 * SR)
    x[k:k + n] += (0.3 * snap * rng.normal(0, 1.5, n) * np.linspace(1, 0, n)).astype(np.float32)
    return x


def test_a_snap_after_the_pick_is_not_a_second_attack():
    notes = [220.0, 246.9, 261.6, 293.7] * 3
    sig = np.concatenate([np.zeros(SR // 4, np.float32)] + [snap_pluck(f, 0.25) for f in notes])
    _, hits = run(sig)
    assert len(hits) == len(notes)


def test_repicking_a_ringing_note_still_counts():
    sig = np.concatenate([np.zeros(SR // 4, np.float32)] + [pluck(220.0, 0.2) for _ in range(6)])
    _, hits = run(sig)
    assert len(hits) == 6
