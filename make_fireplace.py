#!/usr/bin/env python3
"""Synthesize a 90-second ambient firescape -> fireplace_ambient.wav.

The companion piece to music_box_waltz.wav, but the other half of a
cozy winter evening: not music, just a hearth. Layers, all synthesized:

  * fire bed      - low-passed noise with a slow breathing envelope
  * crackles      - hundreds of tiny decaying noise bursts, some in
                    clusters, a few low 'pops' with a downward thump
  * ember hiss    - very quiet high-frequency sizzle
  * wind          - gusting, low-passed noise outside the window, with
                    an occasional faint whistle through the sash
  * snowmelt drip - a handful of sparse pitched plinks with two echoes

Stereo, 44.1 kHz, gentle fade in/out, peak-normalized. Deterministic
per seed.

    python make_fireplace.py              # render the full piece
    python make_fireplace.py --preview    # also render fireplace_preview.png
    python make_fireplace.py --smoke      # 8-second headless self-test
"""

import argparse
import sys
import wave

import numpy as np

SR = 44100
SEED = 1224  # Christmas Eve


# ---------------------------------------------------------------- filters
def _shape(freqs, fn):
    return fn(freqs)


def lowpass(x, fc, order=2):
    """Zero-phase FFT lowpass with a gentle Butterworth-ish slope."""
    n = len(x)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    g = 1.0 / np.sqrt(1.0 + (freqs / fc) ** (2 * order))
    return np.fft.irfft(np.fft.rfft(x) * g, n)


def highpass(x, fc, order=2):
    n = len(x)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    g = 1.0 / np.sqrt(1.0 + (fc / np.maximum(freqs, 1e-9)) ** (2 * order))
    return np.fft.irfft(np.fft.rfft(x) * g, n)


def smooth_envelope(n, rate_hz, rng, floor=0.0):
    """Slow, wandering envelope in [floor, ~1]: low-rate noise, softened."""
    m = max(8, int(n * rate_hz / SR) + 8)
    ctrl = np.maximum(rng.normal(0.6, 0.25, m), floor)
    env = np.interp(np.linspace(0, m - 1, n), np.arange(m), ctrl)
    # gentle extra smoothing
    k = max(3, int(SR * 0.05))
    kernel = np.hanning(k)
    kernel /= kernel.sum()
    return np.convolve(env, kernel, mode="same")


def place(track, start_s, sig, pan):
    """Add mono `sig` into stereo `track` at time `start_s` with pan in [0,1]."""
    i = int(start_s * SR)
    if i >= len(track):
        return
    j = min(i + len(sig), len(track))
    a = np.cos(pan * np.pi / 2)   # 0 -> full left, 1 -> full right
    b = np.sin(pan * np.pi / 2)
    track[i:j, 0] += sig[: j - i] * a
    track[i:j, 1] += sig[: j - i] * b


# ---------------------------------------------------------------- layers
def fire_bed(n_s, rng):
    """Low roaring heat: dark low-passed noise that breathes."""
    x = rng.normal(0, 1, n_s)
    x = lowpass(x, 220.0, order=2)
    x += 0.25 * lowpass(rng.normal(0, 1, n_s), 90.0, order=3)  # deeper rumble
    env = smooth_envelope(n_s, 0.35, rng, floor=0.55)
    x *= env
    return x / np.max(np.abs(x))


def ember_hiss(n_s, rng):
    x = highpass(rng.normal(0, 1, n_s), 5000.0, order=1)
    env = smooth_envelope(n_s, 0.8, rng, floor=0.3)
    x *= env
    return x / np.max(np.abs(x))


def make_crackle(rng, big=False):
    """A single snap: exponentially decaying noise burst, dur 1-14 ms."""
    dur = rng.uniform(0.001, 0.014) if not big else rng.uniform(0.02, 0.06)
    n = max(16, int(SR * dur))
    t = np.arange(n)
    env = np.exp(-t / (n * (0.35 if not big else 0.25)))
    x = rng.normal(0, 1, n) * env
    if not big:
        x = np.diff(x, prepend=0.0)          # brighten: crude highpass
        x *= rng.uniform(0.6, 1.4)           # brightness varies per snap
    else:
        # a pop with a low body thump sliding down
        f0 = rng.uniform(90.0, 140.0)
        glide = f0 * (0.55 ** (t / n))
        phase = 2 * np.pi * np.cumsum(glide) / SR
        x = x * 0.3 + 0.7 * np.sin(phase) * env
    peak = np.max(np.abs(x))
    return x / peak if peak > 0 else x


def crackle_track(n_s, rng):
    """Scatter crackles: mostly lone snaps, sometimes clusters, few pops."""
    track = np.zeros(n_s)
    t = 0.5
    while t < n_s / SR - 0.5:
        t += rng.uniform(0.02, 0.6)          # irregular arrival times
        burst = 1 + int(rng.exponential(1.4))  # 1 usually, up to ~8 in a run
        base_amp = rng.lognormal(mean=-2.2, sigma=0.9)
        for k in range(burst):
            big = rng.random() < 0.02
            amp = base_amp * rng.uniform(0.5, 1.0) * (4.0 if big else 1.0)
            sig = make_crackle(rng, big=big)
            i = int(t * SR) + int(k * rng.uniform(0.01, 0.05) * SR)
            j = min(i + len(sig), len(track))
            if i < len(track):
                track[i:j] += sig[: j - i] * min(amp, 0.9)
    return track


def wind_layer(n_s, rng):
    """Gusts outside: dark swells plus a faint sash whistle."""
    x = lowpass(rng.normal(0, 1, n_s), 380.0, order=2)
    # gust envelope: broad gaussian bumps at random centers
    t = np.arange(n_s) / SR
    env = np.zeros(n_s)
    tc = 3.0
    while tc < n_s / SR:
        tc += rng.uniform(10.0, 22.0)
        amp = rng.uniform(0.35, 1.0)
        width = rng.uniform(3.0, 7.0)
        env += amp * np.exp(-0.5 * ((t - tc) / width) ** 2)
    env += 0.25 * smooth_envelope(n_s, 0.15, rng, floor=0.0)  # constant breath
    env = np.clip(env, 0.0, 1.3)
    x = x * env
    x /= np.max(np.abs(x)) + 1e-9

    # faint whistle: a couple of detuned sine tones, vibrato, gated by gusts
    whistle = np.zeros(n_s)
    for f in (523.0, 784.0):
        vib = 1.0 + 0.008 * np.sin(2 * np.pi * rng.uniform(4.5, 6.0) * t)
        whistle += np.sin(2 * np.pi * f * vib * t + rng.uniform(0, 6.28))
    gate = np.clip(env - 0.75, 0.0, None) * 0.5
    whistle = whistle * gate * smooth_envelope(n_s, 0.5, rng, floor=0.2)
    return x + 0.05 * whistle / (np.max(np.abs(whistle)) + 1e-9)


def add_drips(track, dur_s, rng):
    """A few snowmelt plinks from the eaves, each with two soft echoes."""
    lo, hi = 1.0, max(2.0, dur_s - 1.5)
    t_count = int(rng.integers(5, 9) * max(0.0, dur_s - 3.0) / 90.0)
    for _ in range(t_count):
        t0 = rng.uniform(lo, hi)
        f0 = rng.uniform(1700.0, 2900.0)
        for echo, amp, dt in ((0, 1.0, 0.0), (1, 0.30, 0.11), (2, 0.12, 0.23)):
            n = int(SR * 0.05)
            t = np.arange(n)
            glide = f0 * (0.55 ** (t / n))
            phase = 2 * np.pi * np.cumsum(glide) / SR
            sig = np.sin(phase) * np.exp(-t / (SR * 0.011))
            sig[:64] *= np.linspace(0, 1, 64)
            place(track, t0 + dt, sig * amp * rng.uniform(0.035, 0.06),
                  pan=rng.uniform(0.15, 0.85))


# ---------------------------------------------------------------- render
def render_full(dur_s, seed=SEED):
    rng = np.random.default_rng(seed)
    n_s = int(dur_s * SR)
    track = np.zeros((n_s, 2))

    for ch in (0, 1):
        track[:, ch] += fire_bed(n_s, rng) * 0.16
        track[:, ch] += ember_hiss(n_s, rng) * 0.012
        # crackles decorrelated per channel
        cr = crackle_track(n_s, rng)
        track[:, ch] += cr * 0.45 * (1.0 if ch == 0 else 0.92)

    # wind: mostly mono-centered, spread via tiny inter-channel delay
    w = wind_layer(n_s, rng)
    d = int(SR * 0.013)
    track[:, 0] += w * 0.065
    track[d:, 1] += w[:-d] * 0.065

    add_drips(track, dur_s, rng)

    # keep sub-35 Hz rumble out: inaudible on most speakers, eats headroom
    for ch in (0, 1):
        track[:, ch] = highpass(track[:, ch], 35.0, order=2)

    # fades: 4 s in, 6 s out
    fi, fo = int(SR * 4.0), int(SR * 6.0)
    fade_in = np.linspace(0, 1, fi) ** 1.5
    fade_out = np.linspace(1, 0, fo) ** 1.5
    track[:fi] *= fade_in[:, None]
    track[-fo:] *= fade_out[:, None]

    peak = np.max(np.abs(track))
    track = track / peak * 0.85
    assert np.all(np.isfinite(track)), "non-finite samples!"
    return track


def write_wav(path, track):
    data = (track * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def render_preview(track, path="fireplace_preview.png"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    dur = len(track) / SR
    t = np.arange(len(track)) / SR
    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(12, 7.5), dpi=150,
        gridspec_kw={"height_ratios": [1, 1.4], "hspace": 0.08},
        facecolor="#141019")

    # --- waveform (envelope, both channels overlaid) ---
    ax1.set_facecolor("#141019")
    step = max(1, len(track) // 4000)
    for ch, color in ((0, "#f4a259"), (1, "#e76f51")):
        env = np.abs(track[::step, ch])
        tt = t[::step]
        ax1.fill_between(tt, env, color=color, alpha=0.45, linewidth=0)
    ax1.set_title("Hearth at the Edge of the Storm — 90 s ambient firescape",
                  color="#f6e7cb", fontsize=13, pad=10)
    ax1.set_ylabel("envelope", color="#c9b896", fontsize=9)
    ax1.tick_params(colors="#8a7d66", labelsize=8)
    for s in ax1.spines.values():
        s.set_color("#3a3244")

    # --- spectrogram ---
    n_fft = 4096
    segs, freqs, times, im = plt.specgram(
        track[:, 0], NFFT=n_fft, Fs=SR, noverlap=n_fft - 1024,
        cmap="magma", scale="dB")
    im.set_clim(-120, -30)
    ax2.set_facecolor("#141019")
    ax2.set_yscale("log")
    ax2.set_ylim(60, SR // 2)
    ax2.set_xlim(0, dur)
    ax2.set_xlabel("seconds", color="#c9b896", fontsize=9)
    ax2.set_ylabel("Hz", color="#c9b896", fontsize=9)
    ax2.tick_params(colors="#8a7d66", labelsize=8)
    for s in ax2.spines.values():
        s.set_color("#3a3244")

    fig.savefig(path, bbox_inches="tight", facecolor="#141019")
    plt.close(fig)
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--preview", action="store_true",
                    help="also render fireplace_preview.png (needs matplotlib)")
    ap.add_argument("--smoke", action="store_true",
                    help="render only 8 seconds and check invariants")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    if args.smoke:
        track = render_full(8.0, seed=args.seed)
        rms = float(np.sqrt(np.mean(track ** 2)))
        assert track.shape == (8 * SR, 2)
        assert np.max(np.abs(track)) <= 0.851
        assert rms > 1e-4, "track is silent!"
        print(f"smoke ok: 8.0s stereo, peak={np.max(np.abs(track)):.3f}, rms={rms:.4f}")
        return

    track = render_full(90.0, seed=args.seed)
    write_wav("fireplace_ambient.wav", track)
    rms = float(np.sqrt(np.mean(track ** 2)))
    print(f"wrote fireplace_ambient.wav  dur=90.0s  "
          f"peak={np.max(np.abs(track)):.3f}  rms={rms:.4f}")
    if args.preview:
        print("wrote", render_preview(track))


if __name__ == "__main__":
    main()