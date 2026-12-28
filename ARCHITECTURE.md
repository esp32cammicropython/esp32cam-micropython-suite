# Architecture & Design Decisions

## 1. Modern camera driver

The suite runs on the `cnadler86/micropython-camera-API` firmware, which
wraps the official Espressif `esp32-camera` C driver. This removes the
manual PWDN-pin hacks and I2C-workaround dance of the 2022-era forks:
`cam.deinit()` releases the sensor cleanly, and `capture()` returns a
memoryview that the suite copies and immediately frees (`free_buffer()`)
to keep RAM pressure low.

`lib/esp32cam/camera.py` maps config keys onto that API and applies the
optional sensor tuning keys (`camera.brightness`, `contrast`, ...) with a
best-effort attribute setter that skips anything the flashed firmware
does not implement.

## 2. Asynchronous execution - what is actually true

Two modes, picked at import time:

- **Native async** (`acamera` module, present in the cnadler86 firmware):
  `AsyncCamera.capture()` awaits `cam.acapture()`. The event loop keeps
  running while the driver waits for a frame, so the web server handles
  other clients during captures. This is genuinely concurrent.
- **Fallback** (no `acamera`): the synchronous camera is wrapped with
  yield points (`await asyncio.sleep(0)`) around the blocking capture.
  The event loop can only run *between* captures, not during them.

The previous release marketed the fallback as "true non-blocking
multitasking". It is not, and the docs no longer claim it. `uasyncio` is
imported as `asyncio` with a `uasyncio` fallback, so the code runs on
current and older MicroPython builds.

## 3. Singleton SD card management

Creating multiple `machine.SDCard` instances causes hardware collisions.
`lib/esp32cam/sd.py` keeps module-level singleton state: the first
successful mount configuration wins, later callers with different
settings reuse it (with a warning), and every `mount()` re-verifies the
OS mount point before trusting cached state. Mount parameters (`slot`,
optional SPI pins, frequency) come from `config.json`; the default is the
plain AI-Thinker SDMMC slot-1 wiring, which leaves GPIO 4, 12 and 13 free
in 1-bit mode for the flash LED, battery ADC and ultrasonic sensor.

## 4. Modular app launcher

`main.py` loads `config.json`, picks `app.mode`, and calls `app.run(cfg)`.
Async apps call `asyncio.run()` internally; the launcher is unaware of
the difference. There is exactly ONE crash-fallback path: a crashing app
raises out of `run()`, the launcher catches it, switches `wifi.mode` to
`ap`, and starts the sync safe-mode streamer. (The previous release
duplicated this fallback inside each app AND in the launcher, and both
led to a server that could not stream - see FIXES.md.)

The sync server (`httpd.py`) is deliberately minimal but functional:
`/mjpeg`, `/capture`, `/api/*`. The full UI (settings, gallery, video
recording, OTA) lives in `httpd_async.py` and is used by the
`streamer_async` and `video` modes.

## 5. Web server hardening

- `Content-Length` is computed from UTF-8 byte length everywhere (the
  pages contain emoji; counting characters truncated responses).
- `GET /api/config` strips passwords unless `httpd.expose_secrets` is
  explicitly true.
- `POST /api/settings` deep-merges over the stored config instead of
  replacing it; an empty password field keeps the stored password.
- `POST /api/upload` parses multipart data in bytes (binary-safe),
  sanitizes the filename, and caps uploads at 64 KB.
- Deleting files is POST-only.

## 6. MQTT

`lib/esp32cam/mqtt.py` speaks MQTT v5 over a raw socket to avoid the RAM
cost of a full client library. It sends the configured username/password
in CONNECT, negotiates Maximum Packet Size 20480 so JPEG frames are not
refused, pings the broker when idle (so `connected` stays truthful), and
retries a failed publish exactly once before reporting failure. Home
Assistant discovery (`ha_discovery.py`) publishes retained configs for a
camera entity, the motion binary sensor and optional battery/distance
sensors.

## 7. Time

`ntp.py` syncs via `ntptime` and then actually applies
`ntp.timezone_offset` (fractional hours supported) by rewriting the RTC,
verifying the write by reading it back (two known RTC tuple layouts on
different ports). Timestamps in filenames, logs and MQTT payloads are
therefore local time, not UTC.
