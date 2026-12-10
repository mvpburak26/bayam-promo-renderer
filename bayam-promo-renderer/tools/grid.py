"""Precise beat grid + per-bar energy map.  usage: python grid.py file.wav"""
import sys, numpy as np
sys.path.insert(0, __import__("os").path.dirname(__file__))
from beats import load, onset_env
x, sr = load(sys.argv[1]); env, fps = onset_env(x, sr)
# fine tempo search 85-96 BPM, phase search
best = None
for bpm in np.arange(86.0, 95.0, 0.01):
    period = 60 * fps / bpm
    for ph in np.arange(0, period, 0.5):
        idx = np.round(np.arange(ph, len(env) - 1, period)).astype(int)
        sc = env[idx].mean()
        if best is None or sc > best[0]: best = (sc, bpm, ph)
sc, bpm, ph = best
T = 60 / bpm; t0 = ph / fps
print(f"BPM {bpm:.2f}  beat {T:.4f}s  first beat {t0:.3f}s")
# per-bar energy (4 beats), full band + low band (<150Hz) + high (>4k)
hop = 512; n = 2048
fr = np.lib.stride_tricks.sliding_window_view(np.pad(x, (n // 2, n // 2)), n)[::hop] * np.hanning(n)
S = np.abs(np.fft.rfft(fr, axis=1)); f = np.fft.rfftfreq(n, 1 / sr); tf = np.arange(len(S)) * hop / sr
def band(lo, hi): return (S[:, (f >= lo) & (f < hi)] ** 2).sum(1)
lo, mid, hi = band(30, 150), band(150, 4000), band(4000, 12000)
bar = 4 * T; k = 0; t = t0
print(" bar   time   low   mid   high  (dB)")
while t + bar < len(x) / sr:
    m = (tf >= t) & (tf < t + bar)
    db = lambda e: 10 * np.log10(e[m].mean() + 1e-12)
    print(f"{k:4d} {t:6.2f} {db(lo):6.1f}{db(mid):6.1f}{db(hi):6.1f}")
    k += 1; t += bar
