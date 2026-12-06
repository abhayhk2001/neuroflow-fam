import numpy as np
from scipy import signal

ARTIFACT_LIMIT = 100


class LoadEstimator:
    def __init__(self, rate: int) -> None:
        self.rate = rate
        self.window_size = 2 * rate
        self.bandpass = signal.butter(4, [1, 40], btype="bandpass", fs=rate, output="sos")
        self.notch = signal.iirnotch(60, Q=30, fs=rate)
        self.baseline: tuple[float, float] | None = None
        self.smoothed = 0.0

    def filter_window(self, samples: np.ndarray) -> np.ndarray:
        return signal.sosfiltfilt(self.bandpass, signal.filtfilt(*self.notch, samples, axis=0), axis=0)

    def raw_load(self, samples: np.ndarray) -> float | None:
        filtered = self.filter_window(samples)
        if not np.all(np.isfinite(filtered)) or np.max(np.abs(filtered)) > ARTIFACT_LIMIT:
            return None

        frequencies, power = signal.welch(filtered, fs=self.rate, nperseg=self.rate, axis=0)
        theta = power[(frequencies >= 4) & (frequencies < 8), :2].sum(axis=0).mean()
        alpha = power[(frequencies >= 8) & (frequencies < 12), 2:].sum(axis=0).mean()
        if theta <= 0:
            return None
        return float(np.log(theta / (alpha + 1e-12)))

    def recording_loads(self, samples: np.ndarray) -> list[float]:
        return [
            load
            for start in range(0, len(samples) - self.window_size + 1, self.rate)
            if (load := self.raw_load(samples[start : start + self.window_size])) is not None
        ]

    def set_baseline(self, samples: np.ndarray) -> None:
        loads = self.recording_loads(samples)
        if len(loads) < 3:
            raise ValueError("The stored baseline has fewer than three clean windows.")
        self.baseline = float(np.mean(loads)), max(0.1, float(np.std(loads)))

    def observe(self, samples: np.ndarray) -> float | None:
        if self.baseline is None:
            raise RuntimeError("Set the baseline before scoring EEG.")
        if (load := self.raw_load(samples)) is None:
            return None
        mean, deviation = self.baseline
        self.smoothed = 0.4 * (load - mean) / deviation + 0.6 * self.smoothed
        return self.smoothed
