"""
ESP32-CAM Timelapse / Intervalometer Application.

Captures a JPEG every timelapse.interval_seconds and dispatches it to the
SD card, a webhook and MQTT (with Home Assistant camera discovery).

Note: this is a synchronous headless app by design (no web UI needed
between frames); FILE_STRUCTURE.md documents it as such.
"""

import machine
import time
import gc
from esp32cam import get_logger
from esp32cam.board import Board
from esp32cam.camera import Camera
from esp32cam.led import LED
from esp32cam.wifi import WiFiManager
from esp32cam.utils import image_to_base64, send_webhook_json
from esp32cam.sd import SDManager
from esp32cam.mqtt import MQTTManager

try:
    from esp32cam.ha_discovery import HADiscovery
    HA_AVAILABLE = True
except ImportError:
    HA_AVAILABLE = False

log = get_logger("timelapse")

DEFAULT_INTERVAL = 300


def run(cfg):
    log.info("=== Timelapse App Starting ===")

    board = Board(cfg.get("board.variant", "ai_thinker"))
    led = LED(board, cfg=cfg)

    log.info("Connecting to WiFi...")
    wifi = WiFiManager()
    connected = False
    ssid = cfg.get("wifi.sta.ssid")
    password = cfg.get("wifi.sta.password")
    if ssid and password:
        gc.collect()
        connected = wifi.start_sta(ssid, password, hostname="timelapse-cam",
                                   timeout=15,
                                   reconnect=cfg.get("wifi.sta.reconnect", True),
                                   sync_ntp=cfg.get("ntp.enabled", True),
                                   ntp_offset=cfg.get("ntp.timezone_offset", 0))
    else:
        log.warning("No WiFi credentials configured; frames will only be "
                    "saved to the SD card")

    mqtt = None
    if connected and cfg.get("mqtt.enabled", False):
        try:
            mqtt = MQTTManager(cfg)
            if mqtt.connect():
                if HA_AVAILABLE:
                    ha = HADiscovery(mqtt, cfg)
                    ha.publish_camera_discovery()
                else:
                    log.info("HA Discovery skipped (module not installed)")
        except Exception as e:
            log.error("MQTT setup failed: %s", e)

    log.info("Initializing camera for timelapse...")
    cam = Camera(board)
    try:
        gc.collect()
        cam.init(frame_size=cfg.get("camera.frame_size", "SVGA"),
                 quality=cfg.get("camera.quality", 85),
                 quality_legacy=cfg.get("camera.quality_legacy"))
        cam.apply_image_settings(cfg)
    except Exception as e:
        log.error("Camera init failed: %s", e)
        if led.is_available():
            while True:
                led.flash(100)
                time.sleep_ms(100)
        return

    interval = cfg.get("timelapse.interval_seconds", DEFAULT_INTERVAL)
    log.info("Timelapse ready. Capturing every %d seconds.", interval)

    while True:
        try:
            log.info("Capturing timelapse frame...")
            if led.is_available():
                led.flash(100)

            gc.collect()
            jpeg = cam.capture()

            if not jpeg:
                log.error("Capture failed, retrying in %d seconds...", interval)
                time.sleep(interval)
                continue

            log.info("Captured %d bytes", len(jpeg))

            if cfg.get("sd.enabled", True):
                try:
                    sd = SDManager(cfg=cfg)
                    if sd.mount():
                        sd.save_image(jpeg, prefix="timelapse")
                except Exception as e:
                    log.error("SD save failed: %s", e)

            if connected and cfg.get("webhook.enabled"):
                url = cfg.get("webhook.url")
                if url:
                    b64 = image_to_base64(jpeg)
                    if b64:
                        send_webhook_json(url, {
                            "device": "esp32cam-timelapse",
                            "event": "timelapse_frame",
                            "timestamp": time.time(),
                            "image_base64": b64
                        }, timeout=cfg.get("webhook.timeout", 10))
                    del b64
                    gc.collect()

            if mqtt and mqtt.connected:
                try:
                    mqtt.publish_image("image", jpeg)
                except Exception as e:
                    log.error("MQTT publish failed: %s", e)

            del jpeg
            gc.collect()

            log.info("Sleeping for %d seconds until next frame...", interval)
            time.sleep(interval)

        except Exception as e:
            log.error("Timelapse loop error: %s", e)
            time.sleep(10)
            gc.collect()
