"""Visual regression: скріншот кожної конфігурації порівнюється з еталоном
(tests/baselines/*.png) через Pillow + numpy. Відмінності зберігаються в
artifacts/diff/ (червоні пікселі)."""
import os
import platform
import shutil
import time

from selenium.webdriver.support.ui import WebDriverWait

from conftest import ARTIFACTS, ROOT, SCREENSHOTS
from config import config_id
from visual import check_against_baseline

BASELINES = os.path.join(ROOT, "tests", "baselines")


class TestVisual:
    def test_matches_baseline(self, page, cfg, request):
        WebDriverWait(page, 15).until(
            lambda d: d.execute_script("return !!document.querySelector('#graph .main-svg')"))
        time.sleep(0.5)                                    # завершення анімацій Plotly
        png = page.get_screenshot_as_png()

        name = config_id(cfg)
        os.makedirs(SCREENSHOTS, exist_ok=True)
        with open(os.path.join(SCREENSHOTS, name + ".png"), "wb") as f:   # скріншоти для здачі
            f.write(png)

        baseline_path = os.path.join(
            BASELINES, platform.system().lower(), name + ".png")
        if not os.path.exists(baseline_path):
            baseline_path = os.path.join(BASELINES, name + ".png")

        status, ratio = check_against_baseline(
            png,
            baseline_path,
            os.path.join(ARTIFACTS, "diff", name + ".png"),
            update=request.config.getoption("--update-baselines"),
        )
        if status in ("created", "updated"):
            print(f"еталон {status}: {name}.png")        # перший запуск лише створює еталон
            return
        assert status == "passed", f"відмінність {ratio:.2%} пікселів (див. artifacts/diff/{name}.png)"
