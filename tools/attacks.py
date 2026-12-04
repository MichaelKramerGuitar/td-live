"""A guitar attack detector and envelope follower (Recitation mode's ears), in plain numpy.

Feed it the guitar's audio a chunk at a time (one TouchDesigner frame of samples). It finds pick attacks, a sudden
jump in high-frequency energy (the pick's click) against the recent background, above a level gate, so a slide or
a hammer-on (no new click) doesn't count, while fast 8th-note lines still do. It also follows the envelope, so each
note has an attack, a sustain and a release (ASR): the visuals give birth to a syllable on the attack, keep it
glowing through the sustain and let it settle on the release.
"""
import math
from collections import deque

import numpy as np


class Attacks:
    def __init__(self, rate=44100, block=256, sensitivity=1.0, gate_db=-48.0, min_gap=0.11, history=0.09,
                 attack_time=0.06, release_ratio=0.35, release_time=0.12, rearm=0.3, rise=1.25):
        self.rate, self.block = rate, block
        self.sensitivity, self.gate_db, self.min_gap = sensitivity, gate_db, min_gap
        self.hist = deque(maxlen=max(4, int(history * rate / block)))
        self.attack_time, self.release_ratio = attack_time, release_ratio
        self.rel_coef = math.exp(-block / (release_time * rate))
        self.buf = np.zeros(0, np.float32)
        self.prev_sample = 0.0
        self.t = 0.0                          # seconds of audio consumed
        self.last = -1e9                      # time of the last attack
        self.prev_hf = 0.0
        self.env = 0.0                        # smoothed envelope (instant up, released down)
        self.peak = 1e-9                      # the current note's peak envelope
        self.phase = 'silent'
        # one pick, one attack: after an attack the click's energy must fall back (to `rearm` of its peak) before
        # another can count, and a new attack must lift the level over what is already ringing (`rise`): a string
        # snapping back or buzzing makes a click but no new loudness; a fresh pick does
        self.rearm, self.rise = rearm, rise
        self.armed = True
        self.click = 0.0

    @property
    def ratio(self):
        return 4.0 / max(self.sensitivity, 0.05)

    def feed(self, samples):
        """samples: 1-D float array (the newest audio). -> list of (time_seconds, strength 0..1)."""
        x = np.concatenate([self.buf, np.asarray(samples, np.float32).ravel()])
        n = len(x) // self.block
        self.buf = x[n * self.block:]
        out = []
        gate = 10 ** (self.gate_db / 20.0)
        for b in range(n):
            blk = x[b * self.block:(b + 1) * self.block]
            d = np.diff(blk, prepend=self.prev_sample)
            self.prev_sample = float(blk[-1])
            hf = float(np.mean(d * d))
            rms = float(np.sqrt(np.mean(blk * blk)))
            base = float(np.median(self.hist)) if self.hist else hf
            floor = (gate * 0.05) ** 2
            t = self.t + b * self.block / self.rate
            if not self.armed and (hf < self.rearm * self.click or t - self.last > 0.35):
                self.armed = True
            lifts = rms > self.rise * self.env or self.env < gate * 1.5
            if (self.armed and lifts and hf > self.ratio * (base + floor) and hf > self.prev_hf and rms > gate
                    and t - self.last >= self.min_gap):
                strength = max(0.0, min(1.0, math.log10(hf / (base + floor) / self.ratio + 1.0)))
                out.append((t, 0.35 + 0.65 * strength))
                self.last = t
                self.peak = rms
                self.armed, self.click = False, hf
                self.phase = 'attack'
            self.hist.append(hf)
            self.prev_hf = hf
            self.env = max(rms, self.env * self.rel_coef)
            self.peak = max(self.peak, self.env)
            if self.phase != 'silent':
                if t - self.last < self.attack_time:
                    self.phase = 'attack'
                elif self.env > self.release_ratio * self.peak and self.env > gate:
                    self.phase = 'sustain'
                elif self.env > gate * 0.5:
                    self.phase = 'release'
                else:
                    self.phase = 'silent'
        self.t += n * self.block / self.rate
        return out

    def level(self):
        """The current note's envelope, 0..1 of its peak (the sustain's glow, the string's vibration)."""
        return 0.0 if self.phase == 'silent' else min(1.0, self.env / max(self.peak, 1e-9))
