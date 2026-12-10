"""Onset envelope + tempo estimate + beat grid for a wav.
usage: python beats.py file.wav [--grid]
"""
import sys, subprocess, numpy as np

def load(path, sr=22050):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.float32), sr

def onset_env(x, sr, hop=256, n=1024):
    win = np.hanning(n)
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, (n // 2, n // 2)), n)[::hop] * win
    mag = np.log1p(100 * np.abs(np.fft.rfft(frames, axis=1)))
    flux = np.maximum(0, np.diff(mag, axis=0)).sum(1)
    flux = np.concatenate([[0], flux])
    flux -= np.convolve(flux, np.ones(16) / 16, "same")
    return np.maximum(flux, 0), sr / hop

def tempo(env, fps, lo=60, hi=180):
    e = env - env.mean()
    ac = np.correlate(e, e, "full")[len(e) - 1:]
    ac /= ac[0] + 1e-9
    lags = np.arange(len(ac))
    bpm = 60 * fps / np.maximum(lags, 1)
    m = (bpm >= lo) & (bpm <= hi)
    best = lags[m][np.argmax(ac[m])]
    return 60 * fps / best, ac[best], ac

if __name__ == "__main__":
    x, sr = load(sys.argv[1])
    env, fps = onset_env(x, sr)
    bpm, strength, _ = tempo(env, fps)
    rms = np.sqrt(np.mean(x ** 2))
    peaks = np.argsort(env)[::-1]
    picked = []
    for p in peaks:
        if all(abs(p - q) > fps * 0.25 for q in picked):
            picked.append(p)
        if len(picked) >= 16: break
    print(f"dur {len(x)/sr:.2f}s  bpm~{bpm:.1f}  periodicity {strength:.2f}  rms {20*np.log10(rms+1e-9):.1f}dB")
    print("strongest onsets (s):", " ".join(f"{p/fps:.2f}" for p in sorted(picked)))
