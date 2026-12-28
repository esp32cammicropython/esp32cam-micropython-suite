# ESP32-CAM Async Suite

A MicroPython suite for the AI-Thinker ESP32-CAM: live MJPEG streaming,
SD-card video recording, motion detection, a smart doorbell, timelapse and
a water-tank monitor, served from a small async web server.

Built on the maintained [`cnadler86/micropython-camera-API`](https://github.com/cnadler86/micropython-camera-API)
firmware (official Espressif `esp32-camera` driver, MicroPython v1.29,
ESP-IDF 5.5.x). With that firmware the camera capture is genuinely
non-blocking (`await cam.acapture()`), so the web server keeps serving
while frames are captured, and you can stream and record video at the
same time.

## App modes

| Mode | What it does | UI |
|---|---|---|
| `streamer_async` | Live stream + full control panel | Full |
| `video` | Live stream + background MJPEG video recording | Full |
| `motion` | Motion watchdog -> SD / webhook / MQTT alert | none (headless) |
| `doorbell` | Wake, snapshot, notify, deep sleep | none (headless) |
| `timelapse` | Photo every N seconds | none (headless) |
| `tank_monitor` | Ultrasonic distance + periodic photo | none (headless) |
| `streamer` | Minimal sync server (also the crash fallback) | Basic |

Mode is set with `app.mode` in `config.json`; every mode reads the same
configuration.

## Key features

- **Modern firmware base**: official `esp32-camera` driver via
  `cnadler86/micropython-camera-API` - no PWDN hacks, no 2022-era forks.
- **True async capture** on that firmware, with an honest synchronous
  fallback documented in [ARCHITECTURE.md](ARCHITECTURE.md).
- **Singleton SD management** with configurable pins, so multiple
  components never collide on the card.
- **Quality that means what it says**: `camera.quality` is 0-100, higher
  is better, matching the upstream driver (the previous release inverted
  it - see [FIXES.md](FIXES.md)).
- **Home Assistant MQTT discovery** (camera, motion binary sensor,
  battery), MQTT auth + keepalive, optional TLS webhooks/MQTT.
- **Honest docs**: [KNOWN_ISSUES.md](KNOWN_ISSUES.md) lists the real
  hardware limits, and [SECURITY.md](SECURITY.md) states plainly that the
  web server has no authentication.

## Quick start

1. Flash the precompiled `cnadler86` AI-Thinker firmware - see
   [INSTALL.md](INSTALL.md).
2. Upload the files exactly as laid out in [FILE_STRUCTURE.md](FILE_STRUCTURE.md)
   (Thonny or `mpremote`).
3. Boot once with `wifi.sta.ssid` empty: the device opens an AP named
   `ESP32CAM-Setup`; connect, open `http://192.168.4.1`, and enter your
   WiFi credentials on the Settings page. (Or edit `config.json` directly.)
4. Navigate to the IP shown in the serial console.

Full `config.json` reference: [CONFIGURATION.md](CONFIGURATION.md).

## Documentation

- [INSTALL.md](INSTALL.md) - firmware flashing and file upload
- [CONFIGURATION.md](CONFIGURATION.md) - every config.json key
- [ARCHITECTURE.md](ARCHITECTURE.md) - async design, SD singleton, launcher
- [FILE_STRUCTURE.md](FILE_STRUCTURE.md) - what to upload to the device
- [KNOWN_ISSUES.md](KNOWN_ISSUES.md) - honest hardware/browser limits
- [SECURITY.md](SECURITY.md) - read before exposing this on a network
- [CONTRIBUTING.md](CONTRIBUTING.md) - how to build/test locally
- [FIXES.md](FIXES.md) - complete changelog vs. the previous release

## License

GPL-3.0-or-later - see the [LICENSE](LICENSE) file. (The previous release
claimed GPL-3.0 in every file header but shipped no LICENSE file; that is
fixed here.)
