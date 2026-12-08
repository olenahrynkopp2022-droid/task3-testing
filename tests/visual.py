"""Visual regression: порівняння скріншота з еталоном (Pillow + numpy)."""
import io
import os

import numpy as np
from PIL import Image

PIXEL_TOLERANCE = 24        # різниця каналу (0..255), менша за яку вважаємо пікселі однаковими
MAX_DIFF_RATIO = 0.01       # допустима частка відмінних пікселів (1 %)


def load_rgb(source):
    if isinstance(source, (bytes, bytearray)):
        return Image.open(io.BytesIO(source)).convert("RGB")
    return Image.open(source).convert("RGB")


def compare_images(actual, baseline, pixel_tolerance=PIXEL_TOLERANCE):
    """Повертає (частка відмінних пікселів, зображення відмінностей).
    Якщо розміри різні — частка = 1.0."""
    a, b = load_rgb(actual), load_rgb(baseline)
    if a.size != b.size:
        return 1.0, None
    arr_a = np.asarray(a, dtype=np.int16)
    arr_b = np.asarray(b, dtype=np.int16)
    diff = np.abs(arr_a - arr_b).max(axis=2)          # макс. різниця по каналах
    mask = diff > pixel_tolerance
    ratio = float(mask.mean())
    diff_img = np.asarray(b).copy()
    diff_img[mask] = (255, 0, 0)                       # відмінності — червоним
    return ratio, Image.fromarray(diff_img)


def check_against_baseline(png_bytes, baseline_path, diff_path, update=False,
                           max_ratio=MAX_DIFF_RATIO):
    """Повертає (status, ratio): status = created | updated | passed | failed."""
    if update or not os.path.exists(baseline_path):
        os.makedirs(os.path.dirname(baseline_path), exist_ok=True)
        with open(baseline_path, "wb") as f:
            f.write(png_bytes)
        return ("updated" if update else "created"), 0.0
    ratio, diff_img = compare_images(png_bytes, baseline_path)
    if ratio > max_ratio:
        os.makedirs(os.path.dirname(diff_path), exist_ok=True)
        if diff_img is not None:
            diff_img.save(diff_path)
        return "failed", ratio
    return "passed", ratio
