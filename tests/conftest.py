"""Фікстури pytest: живий Flask-сервер, Selenium-драйвери (Chrome/Firefox/Edge та
мобільна емуляція через Chrome DevTools Protocol), скріншоти при падінні,
збір метрик у performance_report.json."""
import json
import os
import sys
import threading
import time

import pytest
from werkzeug.serving import make_server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import CONFIGS, DEVICES, MOBILE_UA, RESPONSIVE_CONFIGS, config_id  # noqa: E402

ARTIFACTS = os.path.join(ROOT, "artifacts")
SCREENSHOTS = os.path.join(ROOT, "screenshots")
METRICS = {}          # (device, browser) -> dict метрик


# ------------------------------------------------------------------ опції CLI
def pytest_addoption(parser):
    parser.addoption("--device", action="append", default=[],
                     help="Запускати лише вказані пристрої (desktop-hd, tablet, iphone-se ...)")
    parser.addoption("--browser", action="append", default=[],
                     help="Запускати лише вказані браузери (chrome, firefox, edge, mobile)")
    parser.addoption("--update-baselines", action="store_true",
                     help="Перезаписати еталонні скріншоти для visual regression")
    parser.addoption("--headed", action="store_true", help="Показувати вікно браузера")


def _selected(config, device, browser):
    devs, brs = config.getoption("--device"), config.getoption("--browser")
    return (not devs or device.key in devs) and (not brs or browser in brs)


def pytest_generate_tests(metafunc):
    """Параметризація без дублювання коду в тестах: матриця береться з config.py."""
    if "cfg" in metafunc.fixturenames:
        source = RESPONSIVE_CONFIGS if "responsive" in metafunc.module.__name__ \
            or "accessibility" in metafunc.module.__name__ else CONFIGS
        cfgs = [c for c in source if _selected(metafunc.config, *c)]
        ids = [config_id(c) if source is CONFIGS else c[0].viewport for c in cfgs]
        metafunc.parametrize("cfg", cfgs, ids=ids, scope="module")


# --------------------------------------------------------------- Flask-сервер
@pytest.fixture(scope="session")
def base_url():
    from app import app as flask_app
    server = make_server("127.0.0.1", 0, flask_app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


# --------------------------------------------------------------------- драйвер
def create_driver(device, browser, headed=False):
    """Створює драйвер для конфігурації. Мобільні пристрої — Chrome з емуляцією
    через Chrome DevTools Protocol (viewport + pixel ratio + user-agent)."""
    from selenium import webdriver

    if browser in ("chrome", "mobile"):
        opts = webdriver.ChromeOptions()
        if not headed:
            opts.add_argument("--headless=new")          # headless для CI/CD
        for arg in ("--no-sandbox", "--disable-dev-shm-usage", "--hide-scrollbars",
                    "--force-device-scale-factor=1" if browser == "chrome" else "--disable-gpu"):
            opts.add_argument(arg)
        driver = webdriver.Chrome(options=opts)
        mobile = browser == "mobile"
        driver.execute_cdp_cmd("Emulation.setDeviceMetricsOverride", {
            "width": device.width, "height": device.height,
            "deviceScaleFactor": device.pixel_ratio if mobile else 1,
            "mobile": mobile,
        })
        if mobile:
            driver.execute_cdp_cmd("Emulation.setUserAgentOverride",
                                   {"userAgent": MOBILE_UA[device.key]})
            driver.execute_cdp_cmd("Emulation.setTouchEmulationEnabled", {"enabled": True})
        return driver

    if browser == "firefox":
        opts = webdriver.FirefoxOptions()
        if not headed:
            opts.add_argument("-headless")
        driver = webdriver.Firefox(options=opts)
    elif browser == "edge":
        opts = webdriver.EdgeOptions()
        if not headed:
            opts.add_argument("--headless=new")
        opts.add_argument("--no-sandbox")
        driver = webdriver.Edge(options=opts)
        driver.execute_cdp_cmd("Emulation.setDeviceMetricsOverride", {
            "width": device.width, "height": device.height,
            "deviceScaleFactor": 1, "mobile": False})
        return driver
    else:
        raise ValueError(f"Невідомий браузер: {browser}")
    driver.set_window_size(device.width, device.height)
    # у Firefox розмір вікна включає рамки: підганяємо внутрішню область до viewport
    inner_w = driver.execute_script("return window.innerWidth")
    inner_h = driver.execute_script("return window.innerHeight")
    driver.set_window_size(device.width + (device.width - inner_w),
                           device.height + (device.height - inner_h))
    return driver


@pytest.fixture(scope="module")
def driver(cfg, request):
    device, browser = cfg
    try:
        drv = create_driver(device, browser, request.config.getoption("--headed"))
    except Exception as exc:  # браузер/драйвер недоступний у цьому середовищі
        pytest.skip(f"{browser} недоступний: {str(exc).splitlines()[0][:120]}")
    drv._cfg = cfg
    yield drv
    drv.quit()


@pytest.fixture
def page(driver, base_url):
    """Відкриває головну сторінку у вже налаштованому драйвері."""
    driver.get(base_url + "/")
    return driver


@pytest.fixture
def record():
    """Запис метрик конфігурації: record(cfg, load_ms=..., sparql_ms=...)."""
    def _record(cfg, **values):
        device, browser = cfg
        entry = METRICS.setdefault((device.key, browser), {
            "device": device.key, "browser": browser,
            "viewport": device.viewport})
        entry.update(values)
    return _record


# -------------------------------------------- скріншоти при падінні та у звіті
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when != "call" or report.passed:
        return
    drv = item.funcargs.get("driver") or item.funcargs.get("page")
    if drv is None:
        return
    os.makedirs(os.path.join(ARTIFACTS, "failures"), exist_ok=True)
    name = "".join(c if c.isalnum() or c in "-_." else "_" for c in item.nodeid)
    path = os.path.join(ARTIFACTS, "failures", name + ".png")
    try:
        drv.save_screenshot(path)
    except Exception:
        return
    try:                       # вбудовуємо скріншот у HTML-звіт pytest-html
        import pytest_html
        import base64
        with open(path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        extra = getattr(report, "extras", [])
        extra.append(pytest_html.extras.png(b64))
        report.extras = extra
    except ImportError:
        pass


# ------------------------------------------------ performance_report.json
def pytest_sessionfinish(session, exitstatus):
    if not METRICS:
        return
    rows = sorted(METRICS.values(), key=lambda r: (r["device"], r["browser"]))
    out = os.path.join(ROOT, "performance_report.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "results": rows}, f, ensure_ascii=False, indent=2)
