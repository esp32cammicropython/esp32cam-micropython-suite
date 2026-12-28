# Fixes in this release

Complete list of defects found in the previous release ("v2" /
`ESP32camMicropython-`) and what changed. Organized by severity; every
entry names the file(s) involved.

## Critical

| # | Defect | Fix |
|---|--------|-----|
| 1 | **Quality inverted**: config validated `camera.quality` as 0-100 higher=better, shipped `85`, but every init passed the value through a legacy 1-63 mapper, so 85 arrived at the driver as 0 (worst quality; 50 -> 20, 100 -> 0). | `camera.quality` is now passed through verbatim (0-100, higher=better, upstream scale). Legacy 1-63 configs use the separate `camera.quality_legacy` key and are converted explicitly. `lib/esp32cam/camera.py`, `camera_async.py`, `config.py`, all apps |
| 2 | **Safe mode could not stream**: the launcher's crash fallback and the `streamer` mode served a stub server returning 501 for every camera endpoint while its docstring claimed MJPEG/settings/gallery/OTA. | `httpd.py` rewritten: real `/mjpeg`, `/capture`, `/api/snap`, status page with diagnostics, LED, reboot. Minimal, honest, working. |
| 3 | **Wrong firmware bricked the boot**: `FRAME_SIZES` referenced `FrameSize` after a failed import -> NameError at import time; camera AND safe mode both died ("dropping to REPL"). | All firmware imports guarded; `FRAME_SIZES` built dynamically from whatever the flashed firmware exposes; every wrapper explains what to do when the API is missing. `camera.py`, `camera_async.py` |
| 4 | **MQTT never sent credentials**: `mqtt.user`/`password` were read from config but the CONNECT packet had no username/password flags. | CONNECT now carries username/password (with the spec-mandated flag combinations). `mqtt.py` |
| 5 | **MQTT connections silently expired**: keepalive advertised 60 s but no PINGREQ was ever sent, so brokers dropped the client after ~90 s and `connected` lied. | PINGREQ/PINGRESP implemented; ping sent when idle > 3/4 keepalive. `mqtt.py` |
| 6 | **Failed publishes reported success**: a mid-send failure reconnected and returned True - the frame was silently lost. | Publish retries once after reconnect and returns False if still undelivered. `mqtt.py` |
| 7 | **Settings page destroyed the config**: saving replaced `/config.json` wholesale, force-enabling webhook and MQTT and randomizing `client_id` on every save. | Settings page sends only the fields it edits; the server deep-merges over the stored config; empty password field keeps the stored password. `httpd_async.py` |
| 8 | **Battery monitor could never work** (motion app): constructed as `BatteryMonitor(adc_pin=..., divider_ratio=...)` (raises TypeError, module takes `cfg`) and read via `get_voltage()`/`get_percentage()` (methods do not exist). | Correct construction and `read_voltage()`/`read_percentage()`. `apps/motion_app.py`, and `video_app`/`streamer_app` pass `BatteryMonitor(cfg)` consistently |
| 9 | **`ha_discovery` was imported but did not exist**: motion/timelapse skipped Home Assistant discovery. | Module implemented (camera entity, motion binary sensor, battery/distance sensors, retained configs). `lib/esp32cam/ha_discovery.py` |

## Major

| # | Defect | Fix |
|---|--------|-----|
| 10 | **Truncated HTTP responses**: `Content-Length` used `len(str)` while the pages contain emoji, cutting off the tail of every page (all three async pages affected). | All senders encode to bytes first and count bytes. `httpd_async.py`, `httpd.py` |
| 11 | **Upload corrupted binary files** and crashed when the filename header was missing (`end_idx` unbound -> UnboundLocalError). | Multipart parsed in bytes, written in binary mode, filename sanitized, 64 KB size limit. `httpd_async.py` |
| 12 | **WiFi password readable by anyone**: `GET /api/config` returned the full config including passwords. | Secrets stripped unless `httpd.expose_secrets: true`. Both servers |
| 13 | **Deleting files was a GET link** (crawler/prefetch hazard). | POST-only via gallery buttons; GET returns 405. `httpd_async.py` |
| 14 | **Motion compared compressed JPEG bytes** (noisy, size-dependent). | Watchdog prefers raw RGB565 at QQVGA, with a documented JPEG fallback; alert capture switches modes cleanly and always restores the watchdog. `apps/motion_app.py` |
| 15 | **Tank ultrasonic defaults collided with the SD card** (GPIO 14/15 = SD CLK/CMD). | Pins configurable (`tank_monitor.trig_pin/echo_pin`), defaults moved to 12/13 (free in 1-bit SD mode), documented. `apps/tank_app.py`, `config.py` |
| 16 | **NTP timezone offset was a no-op** ("apply it in your head") - filenames carried UTC. | Offset (fractional hours) applied to the RTC with read-back verification across known RTC tuple layouts. `lib/esp32cam/ntp.py` |
| 17 | **Hostname never applied**: `start_sta(..., set_hostname=False)` default and no caller passed it. | Applied by default via `dhcp_hostname` (guarded). `lib/esp32cam/wifi.py` |
| 18 | **Webhooks could partial-send** and had no HTTPS. | Full-send loop, HTTPS support (encrypted, unverified - see SECURITY.md), URL parser hardened. `lib/esp32cam/utils.py` |
| 19 | **Doorbell crashed with `sd.enabled: false`** (UnboundLocalError before deep sleep). | `sd = None` initialized. `apps/doorbell_app.py` |
| 20 | **"True async" was oversold**: the shipped `AsyncCamera` wrapped the blocking sync capture in sleep(0) yields. | Now uses the firmware's native `acamera` (`await cam.acapture()`) when available; the sync-wrap fallback is kept but documented honestly. `camera_async.py`, ARCHITECTURE.md |
| 21 | **Double crash fallback** (each app + launcher both fell back). | Single fallback path in `main.py`; apps propagate. All apps |
| 22 | **Config errors bricked the boot**: `_validate()` raised out of `load()`. | Validation failures log and fall back to defaults. `config.py` |
| 23 | **Internally inconsistent defaults**: `config.py` DEFAULTS said `quality: 12` (legacy scale), validation demanded 0-100, shipped config used 85. | DEFAULTS is now the single source of truth and matches the shipped `config.json`. |
| 24 | **38 of 61 config keys were never read** (incl. an entire unused `power`/`ota` schema). | DEFAULTS rebuilt around what the apps read; camera tuning keys are now actually applied (best-effort `apply_image_settings`); dead sections removed and documented. |
| 24b | **LED config keys were never read**: `led.enabled`, `led.gpio` and `led.flash_on_capture` existed in config but the LED was built only from the board table, so `flash_on_capture` silently did nothing and the LED could not be turned off. | `LED(board, cfg=cfg)` honours all three keys; all seven apps pass the config. `lib/esp32cam/led.py`, all apps |
| 24c | **More dead keys**: `httpd.enabled` and `board.psram` were read by nothing, and `wifi.ap.channel` was never passed to `start_ap`. | The two dead keys were removed; the AP channel is now honoured. `config.py`, the three streamer/video apps |

## Housekeeping

| # | Defect | Fix |
|---|--------|-----|
| 25 | Exact duplicate files: `streamer_async_app.py` == `streamer_app_async.py`; `camera_asyncbkpalternate.py` == `camera_async.py` ("bkup" in its copyright). | Removed. |
| 26 | Root `video_app.py` was an older broken draft using `time.strftime` (does not exist in MicroPython). | Removed; the fixed `apps/video_app.py` keeps the manual timestamp formatting. |
| 27 | A complete async camera implementation was stranded inside `test_camera_constructors.py`. | Its acamera approach became the real `camera_async.py`; the file is gone. |
| 28 | No LICENSE file despite GPL-3.0 headers and a README pointing to one. | Full GPL-3.0 text committed; README links it. |
| 29 | README linked `CONFIGURATION.md` (did not exist; the file was named "Configuration reference"). | CONFIGURATION.md written; stale file removed. |
| 30 | Three docs were wrapped in stray ` ```markdown ` fences and rendered as code blocks. | All docs rewritten. |
| 31 | FILE_STRUCTURE.md omitted 6 files that existed and listed modes that didn't match code. | Rewritten and accurate. |
| 32 | "Tests" were manual on-device print scripts, one of them a mislabeled module copy. | Host unit test suite added (`tests/`, CPython) + CI workflow (compileall + unittest, Python 3.10/3.12); on-device diagnostic moved to `tools/check_camera_api.py`. |
| 33 | `battery.adc_pin` default 34/35 were camera data pins. | Default 13 (free in default SD wiring), documented. |
| 34 | `.gitignore` missing. | Added. |
| 35 | Repository metadata: 0 releases, no CI, no contributing guide. | CI workflow, CONTRIBUTING.md, SECURITY.md, FIXES.md added. |

## Deliberately unchanged

- The lemariva-era `sd.slot=2`-style SPI pin experiment was replaced by
  the documented SDMMC slot-1 default (matching the wiring that was
  actually tested), with SPI pins available as config overrides.
- QoS 0 MQTT is kept by design (RAM); KNOWN_ISSUES.md says so plainly.
- The motion app stays synchronous (headless; cheaper).
- No authentication was added to the web server - adding auth properly
  (sessions, hashing) is a feature decision, not a bugfix; SECURITY.md
  documents the current posture instead of pretending it is safe.
