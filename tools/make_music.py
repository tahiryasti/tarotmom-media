#!/usr/bin/env python3
"""Original, royalty-free relaxing oud + kanun music, synthesized from scratch.

Nothing is sampled or downloaded: every note is a physically modelled plucked
string (Karplus-Strong) shaped to sound like an oud (warm, low, fretless) or a
kanun (bright plucked zither with tremolo). Melodies are generated from Turkish
makams, seeded so each video gets its own piece.

Usage: python3 make_music.py out.wav DURATION_SECONDS [SEED]
"""
import sys, hashlib, wave
import numpy as np
from scipy.signal import resample_poly, butter, lfilter, iirpeak, fftconvolve

SR_INT = 96000   # internal rate (finer string tuning)
SR = 48000       # output rate

# Makams as cents above the tonic (one octave + a bit), Turkish-flavoured.
MAKAMS = {
    "hicaz":    [0, 113, 384, 498, 702, 792, 996, 1200],
    "nihavend": [0, 204, 294, 498, 702, 792, 1088, 1200],
    "kurdi":    [0, 90, 294, 498, 702, 792, 996, 1200],
    "rast":     [0, 204, 384, 498, 702, 906, 1088, 1200],
    "ussak":    [0, 150, 294, 498, 702, 792, 996, 1200],
}
TONIC = 146.83   # D3


def freq(degree, scale, octave=0):
    o, d = divmod(degree, 7)
    return TONIC * 2 ** ((scale[d] + 1200 * (o + octave)) / 1200)


def pluck(f, dur, rng, bright=0.5, decay=0.996, sr=SR_INT):
    """Vectorised Karplus-Strong plucked string."""
    n = int(dur * sr)
    N = max(2, int(round(sr / f)))
    exc = rng.uniform(-1, 1, N)
    # soften the attack: low-pass the excitation (lower bright = warmer)
    a = 0.15 + 0.8 * bright
    for _ in range(2):
        exc = lfilter([a], [1, a - 1], exc)
    exc -= exc.mean()
    y = np.zeros(n + N + 1)
    y[:N] = exc
    k = N
    while k < n + 1:
        end = min(k + N, n + 1)
        prev = y[k - N:end - N]
        prev2 = y[k - N - 1:end - N - 1] if k - N - 1 >= 0 else np.concatenate(([0.0], y[k - N:end - N - 1]))
        y[k:end] = decay * 0.5 * (prev + prev2)
        k = end
    y = y[:n]
    env = np.ones(n)
    r = min(n, int(0.05 * sr))
    env[-r:] = np.linspace(1, 0, r)
    return y * env / (np.abs(y).max() + 1e-9)


def body(x, peaks, sr=SR_INT):
    out = x * 0.6
    for fc, q, g in peaks:
        b, a = iirpeak(fc, q, fs=sr)
        out = out + g * lfilter(b, a, x)
    return out


def oud_note(f, dur, rng):
    y = pluck(f, dur, rng, bright=0.25, decay=0.9975)
    y = body(y, [(110, 3, 0.8), (240, 4, 0.6), (520, 5, 0.3)])
    b, a = butter(2, 2600, fs=SR_INT)
    return lfilter(b, a, y)


def kanun_note(f, dur, rng):
    y = pluck(f, dur, rng, bright=0.8, decay=0.9985)
    y = body(y, [(400, 3, 0.4), (1200, 4, 0.3), (2600, 5, 0.2)])
    b, a = butter(2, 6500, fs=SR_INT)
    return lfilter(b, a, y)


def add(track, sig, t, gain):
    i = int(t * SR_INT)
    if i >= len(track):
        return
    j = min(len(track), i + len(sig))
    track[i:j] += gain * sig[:j - i]


def phrase(rng, length, start_deg, end_deg, lo, hi):
    """Random-walk melody over scale degrees, mostly stepwise, ending on end_deg."""
    degs = [start_deg]
    for _ in range(length - 2):
        step = rng.choice([-2, -1, -1, 0, 1, 1, 2], p=[.08, .27, .12, .06, .27, .12, .08])
        degs.append(int(np.clip(degs[-1] + step, lo, hi)))
    degs.append(end_deg)
    return degs


def compose(dur, seed):
    rng = np.random.default_rng(seed)
    name = list(MAKAMS)[seed % len(MAKAMS)]
    scale = MAKAMS[name]
    beat = 60 / rng.uniform(62, 72)
    n = int((dur + 4) * SR_INT)
    oud = np.zeros(n); kanun = np.zeros(n); drone = np.zeros(n)
    rhythms = [[2, 1, 1, 2, 2], [1, 1, 2, 1, 1, 2], [3, 1, 2, 2], [1.5, .5, 2, 1, 1, 2]]

    # oud: slow phrases, answered by kanun an octave up
    t = 0.6
    phrase_no = 0
    while t < dur - 3:
        rh = rhythms[rng.integers(len(rhythms))]
        end = 0 if phrase_no % 2 else 4  # alternate resting on tonic / dominant
        degs = phrase(rng, len(rh), int(rng.choice([0, 2, 4])), end, -2, 7)
        for d, r in zip(degs, rh):
            if t > dur - 2:
                break
            length = r * beat
            add(oud, oud_note(freq(d, scale), min(4.0, length + 1.8), rng), t, 0.55)
            # oud players often re-strike long notes
            if r >= 2 and rng.random() < 0.5:
                add(oud, oud_note(freq(d, scale), 2.0, rng), t + length * 0.5, 0.3)
            t += length
        # kanun answer: arpeggio / tremolo ornament around the phrase end
        k_t = t + 0.15 * beat
        if k_t < dur - 2.5:
            style = rng.integers(3)
            if style == 0:   # rising arpeggio
                for i, d in enumerate([end, end + 2, end + 4, end + 7]):
                    add(kanun, kanun_note(freq(d, scale, 1), 2.5, rng), k_t + i * beat / 3, 0.32)
            elif style == 1:  # kanun tremolo (repeated plucks)
                f = freq(end + 2, scale, 1)
                for i in range(8):
                    add(kanun, kanun_note(f, 1.0, rng), k_t + i * beat / 8, 0.18 + 0.02 * (i % 2))
                add(kanun, kanun_note(freq(end, scale, 1), 2.5, rng), k_t + beat, 0.3)
            else:            # falling run
                for i, d in enumerate([end + 4, end + 3, end + 2, end + 1, end]):
                    add(kanun, kanun_note(freq(d, scale, 1), 2.0, rng), k_t + i * beat / 4, 0.28)
        t += beat * (1.5 + rng.random())
        phrase_no += 1

    # soft drone: tonic + fifth, very quiet, slowly breathing
    tt = np.arange(n) / SR_INT
    for f, g in [(TONIC / 2, 0.5), (TONIC * 1.5 / 2, 0.25), (TONIC, 0.15)]:
        drone += g * np.sin(2 * np.pi * f * tt) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.07 * tt))
    drone *= 0.05

    mix_l = 0.9 * oud + 0.6 * kanun + drone
    mix_r = 0.6 * oud + 0.9 * kanun + drone   # oud a bit left, kanun a bit right
    st = np.stack([mix_l, mix_r])
    st = resample_poly(st, 1, SR_INT // SR, axis=1)

    # small hall reverb: decaying noise impulse response
    ir_len = int(2.2 * SR)
    ir_rng = np.random.default_rng(1)
    decay = np.exp(-np.arange(ir_len) / (0.45 * SR))
    b, a = butter(1, 4000, fs=SR)
    out = []
    for ch in range(2):
        ir = lfilter(b, a, ir_rng.standard_normal(ir_len)) * decay
        ir /= np.sqrt((ir ** 2).sum())
        wet = fftconvolve(st[ch], ir)[:st.shape[1]]
        out.append(0.75 * st[ch] + 0.35 * wet)
    st = np.stack(out)[:, :int(dur * SR)]
    hb, ha = butter(2, 55, btype="highpass", fs=SR)   # remove pluck thump / rumble
    st = lfilter(hb, ha, st, axis=1)

    # fades + normalise to a gentle level
    nn = st.shape[1]
    fi, fo = int(1.2 * SR), int(2.0 * SR)
    st[:, :fi] *= np.linspace(0, 1, fi)
    st[:, -fo:] *= np.linspace(1, 0, fo)
    st /= np.abs(st).max() + 1e-9
    st *= 0.7
    return st, name


def main():
    out, dur = sys.argv[1], float(sys.argv[2])
    seed_txt = sys.argv[3] if len(sys.argv) > 3 else out
    seed = int(hashlib.sha1(seed_txt.encode()).hexdigest()[:8], 16)
    st, name = compose(dur, seed)
    pcm = (np.clip(st.T, -1, 1) * 32767).astype("<i2")
    with wave.open(out, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(f"music: makam {name}, {dur:.0f}s -> {out}")


if __name__ == "__main__":
    main()
