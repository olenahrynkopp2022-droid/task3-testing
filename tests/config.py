"""Матриця тестів: Devices x Browsers. Зміна матриці не потребує правок у тестах."""
from dataclasses import dataclass
from typing import Tuple

MOBILE_UA = {
    "iphone-se": "Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) AppleWebKit/605.1.15 "
                 "(KHTML, like Gecko) Version/15.0 Mobile/15E148 Safari/604.1",
    "iphone-12": "Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) AppleWebKit/605.1.15 "
                 "(KHTML, like Gecko) Version/15.0 Mobile/15E148 Safari/604.1",
    "pixel-5": "Mozilla/5.0 (Linux; Android 11; Pixel 5) AppleWebKit/537.36 "
               "(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36",
    "tablet": "Mozilla/5.0 (iPad; CPU OS 15_0 like Mac OS X) AppleWebKit/605.1.15 "
              "(KHTML, like Gecko) Version/15.0 Mobile/15E148 Safari/604.1",
}


@dataclass(frozen=True)
class Device:
    key: str
    width: int
    height: int
    browsers: Tuple[str, ...]          # chrome | firefox | edge | mobile
    pixel_ratio: float = 1.0

    @property
    def viewport(self):
        return f"{self.width}x{self.height}"


DEVICES = [
    Device("desktop-hd", 1920, 1080, ("chrome", "firefox", "edge")),
    Device("desktop", 1366, 768, ("chrome", "firefox", "edge")),
    Device("tablet", 768, 1024, ("chrome", "mobile"), 2.0),
    Device("iphone-se", 375, 667, ("mobile",), 2.0),
    Device("iphone-12", 390, 844, ("mobile",), 3.0),
    Device("pixel-5", 393, 851, ("mobile",), 2.75),
]

# Усі конфігурації (device, browser) для smoke- і visual-тестів
CONFIGS = [(d, b) for d in DEVICES for b in d.browsers]


def config_id(cfg):
    device, browser = cfg
    return f"{browser}-{device.viewport}-{device.key}"


# Для responsive/accessibility-тестів: по одній конфігурації на пристрій (Chrome;
# мобільні — з емуляцією через CDP)
RESPONSIVE_CONFIGS = [(d, "mobile" if "chrome" not in d.browsers else "chrome") for d in DEVICES]
