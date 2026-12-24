"""Synthesize a cozy music-box winter waltz -> music_box_waltz.wav.

An original little 3/4 lullaby in A minor, rendered as a hand-cranked
music box: inharmonic struck-metal partials, fast exponential decay,
soft oom-pah-pah arpeggio accompaniment, faint 'snow sparkle' grace
notes, and a short convolution reverb tail.

Pure numpy + stdlib wave. Run: python make_musicbox.py
"""
import wave
import numpy as np

SR = 44100
BPM = 96.0                 # quarter-note tempo
BEAT = 60.0 / BPM          # 0.625 s
BAR = 3 * BEAT             # 1.875 s per 3/4 bar
N_BARS = 16
TAIL = 4.0                 # extra seconds for reverb ring-out + flourish

rng = np.random.default_rng(24)  # Christmas Eve, day 24.


def midi_to_freq(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


# NOTE: midi numbers. A4 = 69.
N = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5,
     "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def n(name, octave):
    """e.g. n('A', 4) -> 69"""
    return 12 * (octave + 1) + N[name]


# ---------------------------------------------------------------- arrangement
# (beat_offset_in_bars, midi, length_in_beats, velocity)
melody = [
    # --- A section, bars 1-8: Am F C G | Am F Dm E7 ---
    (0.0, n("A", 4), 1, 1.0), (1.0, n("C", 5), 1, 0.9), (2.0, n("E", 5), 1, 0.95),
    (3.0, n("F", 5), 1.5, 1.0), (4.5, n("E", 5), 0.5, 0.7), (5.0, n("C", 5), 1, 0.8),
    (6.0, n("E", 5), 2, 0.95), (8.0, n("G", 5), 1, 0.9),
    (9.0, n("F", 5), 3, 1.0),                      # leading tone over G
    (12.0, n("E", 5), 1, 0.9), (13.0, n("C", 5), 1, 0.8), (14.0, n("A", 4), 1, 0.85),
    (15.0, n("F", 5), 1, 0.95), (16.0, n("G", 5), 1, 0.9), (17.0, n("A", 5), 1, 1.0),
    (18.0, n("D", 5), 1, 0.9), (19.0, n("F", 5), 1, 0.85), (20.0, n("A", 5), 1, 0.95),
    (21.0, n("B", 4), 2, 0.9), (23.0, n("G", 4), 1, 0.85),  # over E7: B then G#? keep B->B
    # --- B section, bars 9-16: F C Dm E7 | Am F G Am ---
    (24.0, n("A", 5), 2, 1.0), (26.0, n("G", 5), 1, 0.85),
    (27.0, n("E", 5), 1, 0.9), (28.0, n("G", 5), 1, 0.9), (29.0, n("C", 6), 1, 0.95),
    (30.0, n("D", 5), 1, 0.9), (31.0, n("F", 5), 1, 0.85), (32.0, n("A", 5), 1, 0.95),
    (33.0, n("G", 5), 2, 1.0), (35.0, n("B", 5), 1, 0.9),   # over E7
    (36.0, n("A", 5), 1, 1.0), (37.0, n("E", 5), 1, 0.8), (38.0, n("C", 5), 1, 0.8),
    (39.0, n("D", 5), 2, 0.9), (41.0, n("C", 5), 1, 0.8),
    (42.0, n("B", 4), 1, 0.85), (43.0, n("D", 5), 1, 0.85), (44.0, n("F", 5), 1, 0.9),
    (45.0, n("A", 4), 3, 1.0),
]

# Harmony: per bar (root_midi_for_bass, [chord tones on beats 2 and 3])
AM = dict(bass=n("A", 2), tones=[n("E", 4), n("C", 5)])
F  = dict(bass=n("F", 2), tones=[n("C", 4), n("A", 4)])
C  = dict(bass=n("C", 3), tones=[n("G", 4), n("E", 5)])
G  = dict(bass=n("G", 2), tones=[n("D", 4), n("B", 4)])
DM = dict(bass=n("D", 3), tones=[n("F", 4), n("A", 4)])
E7 = dict(bass=n("E", 2), tones=[n("G", 4), n("D", 5)])   # G natural-ish color
PROG = [AM, F, C, G, AM, F, DM, E7, F, C, DM, E7, AM, F, G, AM]

accompaniment = []
for bar, ch in enumerate(PROG):
    t0 = bar * BAR
    accompaniment.append((t0, ch["bass"], 2, 0.55))                    # beat 1: bass
    accompaniment.append((t0 + BEAT, ch["tones"][0], 1, 0.30))         # beat 2
    accompaniment.append((t0 + BEAT, ch["tones"][1], 1, 0.26))
    accompaniment.append((t0 + 2 * BEAT, ch["tones"][0], 1, 0.26))     # beat 3
    accompaniment.append((t0 + 2 * BEAT, ch["tones"][1], 1, 0.30))

# Final flourish: rolled A-minor chord + ascending sparkle arpeggio.
flourish = []
t0 = N_BARS * BAR
for i, m in enumerate([n("A", 3), n("E", 4), n("A", 4), n("C", 5), n("E", 5), n("A", 5)]):
    flourish.append((t0 + i * 0.14, m, 4, 0.45 if i < 3 else 0.35))
# a slow final chord
for m in [n("A", 3), n("E", 4), n("A", 4), n("C", 5)]:
    flourish.append((t0 + 1.4, m, 8, 0.4))

# 'Snow sparkle': sparse, very quiet high grace notes.
sparkle = []
sparkle_notes = [n("E", 6), n("A", 6), n("C", 6), n("E", 5)]
t = 1.0
while t < N_BARS * BAR - 1.0:
    t += rng.uniform(1.2, 2.6)
    if rng.random() < 0.55:
        sparkle.append((t, int(rng.choice(sparkle_notes)), 1, rng.uniform(0.08, 0.16)))


# ------------------------------------------------------------------ timbre
def music_box_note(freq, dur_s, vel):
    """Inharmonic struck-metal partials with exponential decay."""
    length = dur_s + 3.2  # let it ring
    n_s = int(SR * length)
    t = np.arange(n_s) / SR
    # Higher notes ring shorter (like a real comb): tau ~ 1/f-ish
    tau = 2.6 * (330.0 / max(freq, 60.0)) ** 0.8
    tau = min(max(tau, 0.45), 4.0)
    # Music-box partial ratios (inharmonic) and relative amps
    ratios = [1.0, 2.76, 5.40, 8.93, 13.3]
    amps   = [1.00, 0.32, 0.11, 0.05, 0.02]
    sig = np.zeros(n_s)
    for r, a in zip(ratios, amps):
        f = freq * r
        if f > SR * 0.45:
            continue
        decay = np.exp(-t / (tau / (1.0 + 0.8 * (r - 1.0))))
        # tiny random detune shimmer
        sig += a * decay * np.sin(2 * np.pi * f * t + rng.uniform(0, 2 * np.pi))
    # hammer 'tick' transient
    tick_len = int(SR * 0.006)
    tick = rng.normal(0, 1, tick_len) * np.exp(-np.arange(tick_len) / (SR * 0.0012))
    sig[:tick_len] += 0.25 * tick
    # attack (2 ms) to avoid click at t=0
    atk = int(SR * 0.002)
    sig[:atk] *= np.linspace(0, 1, atk)
    # normalize by note, scale by velocity
    peak = np.max(np.abs(sig))
    if peak > 0:
        sig *= vel * 0.9 / peak
    return sig


def place(track, start_s, sig, pan):
    i = int(start_s * SR)
    j = min(i + len(sig), len(track))
    if i >= len(track):
        return
    seg = sig[: j - i]
    track[i:j, 0] += seg * np.cos(pan)
    track[i:j, 1] += seg * np.sin(pan)


total_len = int((N_BARS * BAR + TAIL) * SR)
track = np.zeros((total_len, 2))

for events, is_melody in [(melody, True), (accompaniment, False),
                          (flourish, False), (sparkle, False)]:
    for (b, midi, beats, vel) in events:
        start = b * BEAT
        freq = midi_to_freq(midi)
        sig = music_box_note(freq, beats * BEAT, vel)
        pan = np.pi / 4 + rng.uniform(-0.35, 0.35)  # gentle spread around center
        if not is_melody:
            sig *= 0.9
        place(track, start, sig, pan)

# ------------------------------------------------------------------- reverb
# Short exponential-decay noise IR, FFT-convolved (stereo, decorrelated).
ir_len = int(SR * 1.3)
wet = np.zeros_like(track)
for ch in range(2):
    ir = rng.normal(0, 1, ir_len) * np.exp(-np.arange(ir_len) / (SR * 0.32))
    ir[: int(SR * 0.02)] = 0  # pre-delay
    ir /= np.max(np.abs(ir))
    n_fft = 1
    while n_fft < total_len + ir_len:
        n_fft *= 2
    wet[:, ch] = np.fft.irfft(np.fft.rfft(track[:, ch], n_fft)
                              * np.fft.rfft(ir, n_fft), n_fft)[:total_len]
mix = track + 0.28 * wet

# ------------------------------------------------------------------ finish
# gentle fade-out over last 2.5 s
fade = int(SR * 2.5)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 1.5

peak = np.max(np.abs(mix))
mix = mix / peak * 0.85
assert np.all(np.isfinite(mix))

data = (mix * 32767).astype(np.int16)
with wave.open("music_box_waltz.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(data.tobytes())

rms = float(np.sqrt(np.mean(mix ** 2)))
print(f"wrote music_box_waltz.wav  dur={total_len/SR:.1f}s  peak={peak:.3f}  rms={rms:.4f}")