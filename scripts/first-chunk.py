"""Measure synthetic Turkish speech using a pre-provisioned offline EMA model."""
import os
from time import perf_counter
from importlib.metadata import version

os.environ["HF_HUB_OFFLINE"] = "1"


def main():
    import numpy as np
    from ema_lightning import EMA

    samples = ("Türkiyenin başkenti Ankara.", "Yeni güncelleme yayımlandı.",
               "Önemli bilgiler.", "Yüzde yirmi beş.", "İki bin yirmi altıda.")
    model = EMA(device="cuda")
    timings = []
    for i in range(55):
        start = perf_counter()
        stream = model.stream(samples[i % len(samples)], sample_rate=48000, seed=0)
        first = next(stream)
        timings.append(1000 * (perf_counter() - start))
        audio = np.concatenate([first, *stream]).reshape(-1)
        if not np.isfinite(audio).all() or abs(audio).max() <= .001:
            raise ValueError("Invalid or silent audio")
    print(version("ema-lightning"), version("normalizer-tr"))
    print("Warm p50, p95, p99 (ms)", np.percentile(timings[5:], [50, 95, 99]))


if __name__ == "__main__":
    main()
