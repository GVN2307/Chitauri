"""
Chitauri Mini Tune-DNA Model (Pure NumPy/SciPy)
------------------------------------------------
Computes log-Mel spectrogram features from audio and projects them into a
16-dimensional Tune-DNA embedding + 8 universal tune archetype probabilities:
  0: rock_driven
  1: breezy_melody
  2: upbeat_pop
  3: classical_instrumental
  4: chill_lofi
  5: deep_pathos
  6: electronic_bass
  7: folk_acoustic

Exports compact JSON weights to:
  chitauri_flutter/assets/models/tune_dna_weights.json
"""

import json
import os
import numpy as np
from scipy.signal import stft

TUNE_ARCHETYPES = [
    "rock_driven",
    "breezy_melody",
    "upbeat_pop",
    "classical_instrumental",
    "chill_lofi",
    "deep_pathos",
    "electronic_bass",
    "folk_acoustic",
]

# 8-dim acoustic feature prototypes:
# [bpm_norm, energy, valence, acousticness, spectral_centroid, bass_ratio, mid_ratio, high_ratio]
ARCHETYPE_PROTOTYPES = {
    "rock_driven":            [0.72, 0.88, 0.62, 0.18, 0.74, 0.40, 0.42, 0.18],
    "breezy_melody":          [0.48, 0.46, 0.72, 0.78, 0.48, 0.25, 0.50, 0.25],
    "upbeat_pop":             [0.68, 0.82, 0.86, 0.25, 0.68, 0.35, 0.40, 0.25],
    "classical_instrumental": [0.42, 0.38, 0.50, 0.94, 0.42, 0.20, 0.55, 0.25],
    "chill_lofi":             [0.38, 0.30, 0.48, 0.70, 0.30, 0.45, 0.40, 0.15],
    "deep_pathos":            [0.36, 0.28, 0.18, 0.76, 0.34, 0.30, 0.52, 0.18],
    "electronic_bass":        [0.76, 0.92, 0.68, 0.08, 0.78, 0.55, 0.25, 0.20],
    "folk_acoustic":          [0.58, 0.68, 0.74, 0.82, 0.52, 0.32, 0.48, 0.20],
}


def hz_to_mel(hz: np.ndarray) -> np.ndarray:
    return 2595.0 * np.log10(1.0 + hz / 700.0)


def mel_to_hz(mel: np.ndarray) -> np.ndarray:
    return 700.0 * (10.0 ** (mel / 2595.0) - 1.0)


def build_mel_filterbank(sr: int = 22050, n_fft: int = 1024, n_mels: int = 32) -> np.ndarray:
    low_mel = hz_to_mel(np.array([20.0]))[0]
    high_mel = hz_to_mel(np.array([sr / 2.0]))[0]
    mel_points = np.linspace(low_mel, high_mel, n_mels + 2)
    hz_points = mel_to_hz(mel_points)
    bins = np.floor((n_fft + 1) * hz_points / sr).astype(int)

    fbank = np.zeros((n_mels, n_fft // 2 + 1), dtype=np.float32)
    for m in range(1, n_mels + 1):
        f_left, f_center, f_right = bins[m - 1], bins[m], bins[m + 1]
        for k in range(f_left, f_center):
            if f_center > f_left:
                fbank[m - 1, k] = (k - f_left) / (f_center - f_left)
        for k in range(f_center, f_right):
            if f_right > f_center:
                fbank[m - 1, k] = (f_right - k) / (f_right - f_center)
    return fbank


def extract_mel_summary(samples: np.ndarray, sr: int = 22050, n_fft: int = 1024, n_mels: int = 32) -> np.ndarray:
    """Returns a 32-dim mean log-Mel energy vector from mono PCM samples."""
    _, _, zxx = stft(samples, fs=sr, nperseg=n_fft, noverlap=n_fft // 2)
    power = np.abs(zxx) ** 2
    fbank = build_mel_filterbank(sr=sr, n_fft=n_fft, n_mels=n_mels)
    mel_spec = np.dot(fbank, power)
    log_mel = np.log1p(mel_spec)
    mean_mel = np.mean(log_mel, axis=1)
    norm = np.linalg.norm(mean_mel) + 1e-8
    return (mean_mel / norm).astype(np.float32)


def export_weights(output_path: str) -> None:
    rng = np.random.default_rng(42)
    # 8-dim acoustic feature -> 16-dim Tune-DNA projection matrix (Xavier init)
    w_proj = rng.normal(0.0, np.sqrt(2.0 / (8 + 16)), size=(8, 16)).astype(np.float32)
    b_proj = np.zeros(16, dtype=np.float32)

    payload = {
        "version": "1.0.0",
        "archetypes": TUNE_ARCHETYPES,
        "prototypes": ARCHETYPE_PROTOTYPES,
        "projection_w": np.round(w_proj, 5).tolist(),
        "projection_b": np.round(b_proj, 5).tolist(),
    }

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(f"Exported Tune-DNA mini model weights to {output_path} ({os.path.getsize(output_path)} bytes)")


if __name__ == "__main__":
    out = os.path.join("chitauri_flutter", "assets", "models", "tune_dna_weights.json")
    export_weights(out)
