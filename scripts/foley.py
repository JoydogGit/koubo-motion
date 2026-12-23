"""Original procedural one-shot effects, mono 48 kHz."""
import math
import numpy as np
SR=48000
def env_exp(n, attack=.006, decay=.35):
    t = np.arange(n) / SR
    return np.minimum(1.0, t / max(attack, 1e-4)) * np.exp(-t / decay)


def tone(freq, dur, decay=.35, amp=1.0, partials=None, attack=.006, glide=1.0):
    n = max(1, int(round(dur * SR)))
    t = np.arange(n) / SR
    if glide != 1.0:
        phase = 2 * np.pi * freq * (np.exp(np.log(glide) * t / max(dur, 1e-4)) - 1) * dur / math.log(glide) if abs(glide - 1) > 1e-4 else 2 * np.pi * freq * t
        base = np.sin(phase)
    else:
        base = np.sin(2 * np.pi * freq * t)
    x = base * 0.0
    if partials is None:
        partials = [(1.0, 1.0, 1.0)]
    for ratio, pa, pd in partials:
        if ratio == 1.0 and abs(glide - 1) < 1e-4:
            ph = 2 * np.pi * freq * ratio * t
        else:
            ph = 2 * np.pi * freq * ratio * t
        x += pa * np.sin(ph) * np.exp(-t / (decay * pd))
    x *= amp * np.minimum(1.0, t / max(attack, 1e-4))
    return x


def noise_burst(dur, lo=300, hi=2000, decay=.25, attack=.01, seed=1, curve=.5):
    rng = np.random.default_rng(seed)
    n = max(1, int(round(dur * SR)))
    t = np.arange(n) / SR
    raw = rng.standard_normal(n)
    # band-limit via rfft smooth mask
    spec = np.fft.rfft(raw)
    freqs = np.fft.rfftfreq(n, 1 / SR)
    mask = np.zeros_like(freqs)
    c = math.sqrt(lo * hi)
    width = max(1e-6, (hi - lo) / 2)
    mask = np.exp(-0.5 * ((np.log(np.maximum(freqs, 1)) - math.log(c)) / (math.log(1 + width / c))) ** 2)
    x = np.fft.irfft(spec * mask, n=n)
    x = x / max(1e-9, np.max(np.abs(x)))
    env = np.minimum(1.0, t / max(attack, 1e-4)) * np.exp(-t / max(decay, 1e-4))
    return x * env


def norm_peak(x, peak):
    p = np.max(np.abs(x))
    if p < 1e-9:
        return x
    return x * (peak / p)


def add_at(x, arr, offset=0, gain=1.0):
    s = int(round(offset))
    if s >= len(x) or s + len(arr) <= 0:
        return
    a0 = max(0, -s)
    n = min(len(arr) - a0, len(x) - s)
    if n > 0:
        x[s + a0:s + a0 + n] += arr[a0:a0 + n] * gain


def s_chime(base=880, dur=1.1, decay=.55, peak=.22, bright=1.0, seed=1):
    n = int(dur * SR)
    x = np.zeros(n)
    parts = [(1.0, 1.0, 1.0), (2.01, .42 * bright, .78), (3.02, .24 * bright, .6),
             (4.10, .12 * bright, .48), (5.35, .06 * bright, .38)]
    for off, amp in [(0.0, 1.0), (0.055, .55)]:
        y = tone(base, dur - off, decay=decay, amp=amp, partials=parts)
        add_at(x, y, off * SR, 1.0)
    add_at(x, norm_peak(noise_burst(.02, 2500, 9000, decay=.015, seed=seed), 1.0), 0, .12 * peak)
    return norm_peak(x, peak)


def s_tick(peak=.12, freq=1900, seed=2):
    dur = .09
    x = tone(freq, dur, decay=.022, amp=1.0, partials=[(1, 1, 1), (1.9, .3, .5)])
    add_at(x, norm_peak(noise_burst(.03, 2500, 8000, decay=.012, seed=seed), 1.0), 0, .35)
    return norm_peak(x, peak)


def s_pop(peak=.16, f0=190, seed=3):
    dur = .16
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * np.exp(-t / .05) + 70
    phase = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(phase) * np.exp(-t / .055) * np.minimum(1, t / .004)
    add_at(x, norm_peak(noise_burst(.025, 800, 5000, decay=.018, seed=seed), 1.0), 0, .25)
    return norm_peak(x, peak)


def s_whoosh(peak=.18, dur=.65, lo=250, hi=1800, rise=.20, seed=4, sweep=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    # overlapping band-noise swells colored organically
    for k, (dl, w) in enumerate([(0, .55), (.12, .45), (.25, .30)]):
        y = noise_burst(dur, lo * (1 + .35 * k), hi * (.7 + .25 * k), decay=dur * .45, attack=rise, seed=seed + k)
        s = int(dl * dur * SR)
        if s < n:
            x[s:] += y[:n - s] * w
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.4
    # add small airy sweep sine
    fs = 260 * (1 + sweep * 1.6 * (t / dur) ** 1.5)
    x += 0.18 * np.sin(2 * np.pi * np.cumsum(fs) / SR) * env
    x *= env
    return norm_peak(x, peak)


def s_thump(peak=.20, f0=86, f1=44, dur=.55, seed=5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / .10)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .18) * np.minimum(1, t / .005)
    add_at(x, norm_peak(noise_burst(.12, 80, 500, decay=.06, seed=seed), 1.0), 0, .35)
    return norm_peak(x, peak)


def s_boom(peak=.24, dur=1.0, seed=6):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * (44 + 46 * np.exp(-t / .09)) * t) * np.exp(-t / .30) * np.minimum(1, t / .006)
    add_at(x, norm_peak(noise_burst(.5, 60, 420, decay=.22, seed=seed), 1.0), 0, .35)
    yt = tone(392, dur, decay=.55, amp=.12, partials=[(1, 1, 1), (2, .25, .6)])
    add_at(x, yt, 0, 1.0)
    return norm_peak(x, peak)


def s_coin(peak=.22, base=1450, seed=7):
    dur = .9
    x = np.zeros(int(dur * SR))
    for off, amp, f in [(0, 1.0, base), (.07, .65, base * 1.33), (.16, .45, base * 1.5)]:
        y = tone(f, dur - off, decay=.35, amp=amp,
                 partials=[(1, 1, 1), (1.47, .55, .8), (2.09, .35, .6), (2.56, .22, .5), (3.33, .12, .4)])
        add_at(x, y, off * SR, 1.0)
    add_at(x, norm_peak(noise_burst(.02, 5000, 12000, decay=.014, seed=seed), 1.0), 0, .2)
    return norm_peak(x, peak)


def s_wave(peak=.15, dur=1.25, seed=8):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = noise_burst(dur, 220, 950, decay=dur * .9, attack=.12, seed=seed) * .9
    x += noise_burst(dur, 350, 1400, decay=dur * .6, attack=.22, seed=seed + 1) * .45
    swell = (.55 + .45 * np.sin(2 * np.pi * (t / dur) * 1.4 - 1.0))
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** .8
    return norm_peak(x * swell * env, peak)


def s_sparkle(peak=.15, dur=.8, seed=9):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    x = np.zeros(n)
    for k in range(8):
        off = rng.uniform(0, dur * .55)
        f = rng.uniform(1800, 4200)
        dd = rng.uniform(.12, .28)
        y = tone(f, dur - off, decay=dd, amp=1.0, partials=[(1, 1, 1), (2.01, .25, .6)])
        add_at(x, y, off * SR, 0.8 - k * .06)
    return norm_peak(x, peak)
