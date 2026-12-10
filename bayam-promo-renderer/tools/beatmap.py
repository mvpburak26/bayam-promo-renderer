import sys, numpy as np
sys.path.insert(0, __import__("os").path.dirname(__file__))
from beats import load
x, sr = load(sys.argv[1]); bpm, t0, a, b = map(float, sys.argv[2:6])
T = 60 / bpm; hop = 512; n = 2048
fr = np.lib.stride_tricks.sliding_window_view(np.pad(x, (n // 2, n // 2)), n)[::hop] * np.hanning(n)
S = np.abs(np.fft.rfft(fr, axis=1)); f = np.fft.rfftfreq(n, 1 / sr); tf = np.arange(len(S)) * hop / sr
lo = (S[:, (f >= 30) & (f < 150)] ** 2).sum(1); hi = (S[:, (f >= 4000)] ** 2).sum(1); al = (S ** 2).sum(1)
k = int(np.ceil((a - t0) / T))
while t0 + k * T < b:
    t = t0 + k * T; m = (tf >= t) & (tf < t + T); m1 = (tf >= t) & (tf < t + 0.08)
    db = lambda e, mm: 10 * np.log10(e[mm].mean() + 1e-12)
    print(f"beat {k:4d} bar {k//4:3d}.{k%4+1}  t={t:7.3f}  all {db(al,m):5.1f}  low {db(lo,m):5.1f}  lowHit {db(lo,m1):5.1f}  hi {db(hi,m):5.1f}")
    k += 1
