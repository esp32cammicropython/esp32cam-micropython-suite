# Configuration Reference

Everything is controlled by `/config.json` on the device. The file ships
with an empty `wifi.sta.ssid`: on first boot the device opens the
`ESP32CAM-Setup` access point where you configure WiFi in the browser.
Every key below also has a default in `lib/esp32cam/config.py` (DEFAULTS),
so sections can be omitted entirely.

A config value that fails validation does **not** brick the boot: the
launcher logs the error and falls back to defaults.

## Application mode

```json
"app": { "mode": "streamer_async" }
```

One of: `streamer_async` (full async UI), `video` (stream + background
recording), `motion`, `doorbell`, `timelapse`, `tank_monitor`, `streamer`
(minimal sync server / crash fallback), `setup`.

## Camera

```json
"camera": {
    "frame_size": "SVGA",
    "quality": 85,
    "quality_legacy": null,
    "hmirror": false,
    "vflip": false
}
```

- `quality`: **0-100, HIGHER = better** (upstream esp32-camera scale;
  85 is the driver default). This is measured directly at the driver -
  no re-mapping.
- `quality_legacy`: optional escape hatch for old 1-63 configs
  (lower = better). When set (1-63), it wins over `quality` and is
  converted (`map_quality`).
- `frame_size`: `QQVGA` ... `QXGA` (whichever the flashed firmware
  supports; JPEG strongly recommended above QVGA).
- The remaining keys (`brightness`, `contrast`, `saturation`,
  `special_effect`, `whitebal`, `awb_gain`, `wb_mode`, `aec2`,
  `aec_value`, `agc_gain`, `gainceiling`, `bpc`, `wpc`, `raw_gma`,
  `lenc`, `dcw`, `colorbar`) are applied best-effort after init; keys the
  firmware does not implement are skipped with a debug log.

The `video` app defaults to QVGA @ 50 when its section omits them;
recording caps at 5 FPS / 300 s per clip via the web UI (both clamped
server-side).

## WiFi

```json
"wifi": {
    "mode": "sta",
    "sta": {
        "ssid": "",
        "password": "",
        "hostname": "esp32cam",
        "reconnect": true
    },
    "ap": { "ssid": "ESP32CAM-Setup", "password": "", "channel": 1 }
}
```

- Empty `sta.ssid` -> first boot starts the setup AP (captive portal).
- `hostname` is applied via DHCP (visible in your router) and as mDNS
  name (`esp32cam.local` where the firmware supports mDNS).
- `ap.password` empty -> open AP; set a WPA2 password for a closed AP.

## SD card

```json
"sd": {
    "enabled": true,
    "mount_point": "/sd",
    "gallery_dir": "/sd/captures",
    "slot": 1,
    "sck": null, "mosi": null, "miso": null, "cs": null,
    "freq": 20000000
}
```

Default `slot: 1` is the AI-Thinker SDMMC wiring. Set `sck/mosi/miso/cs`
(all of them) to force SPI mode on custom pins; on any mount failure the
manager falls back to the firmware default and logs what it did. In
1-bit mode GPIO 4/12/13 stay free for peripherals. Card must be FAT32.

## LED / diagnostics

```json
"led": { "enabled": true, "gpio": 4, "flash_on_capture": false },
"httpd": { "enabled": true, "port": 80, "expose_secrets": false }
```

`flash_on_capture: true` strobes the white LED on every capture.
`expose_secrets: true` makes `GET /api/config` return passwords (you
almost certainly want this false; see SECURITY.md).

## MQTT

```json
"mqtt": {
    "enabled": false,
    "broker": "",
    "port": 1883,
    "client_id": "esp32cam",
    "user": "",
    "password": "",
    "topic_prefix": "esp32cam",
    "keepalive": 60,
    "tls": false
}
```

- Credentials are sent in the CONNECT packet; brokers requiring auth work.
- `keepalive`: the client sends PINGREQ when idle > 3/4 of this, so
  brokers do not drop the connection between events.
- `tls: true` -> use port 8883 typically; encryption without certificate
  verification (no CA bundle on device).
- Topics: `<topic_prefix>/image` (JPEG), `<topic_prefix>/motion_state`
  (ON/OFF), `<topic_prefix>/battery`, `<topic_prefix>/event`, plus Home
  Assistant discovery under `homeassistant/...` (retained).

## Webhook

```json
"webhook": { "enabled": false, "url": "", "timeout": 10 }
```

POSTs JSON with the event and a base64 image to `url`. Supports
`https://` (encrypted, not certificate-verified).

## Battery

```json
"battery": { "enabled": false, "adc_pin": 13, "divider_ratio": 2.0,
             "min_voltage": 3.0, "max_voltage": 4.2, "low_threshold": 20 }
```

Your hardware needs a voltage divider into the ADC pin. `adc_pin` default
13 assumes the classic 1-bit-SD wiring; on other wirings pick a genuinely
free GPIO (see KNOWN_ISSUES.md section 1).

## Per-app sections

```json
"motion":     { "threshold": 1500, "cooldown_seconds": 10, "check_interval_ms": 500 },
"timelapse":  { "interval_seconds": 300 },
"doorbell":   { "wake_gpio": null },
"tank_monitor": { "use_ultrasonic": false, "trig_pin": 12, "echo_pin": 13,
                  "sleep_seconds": 21600, "sleep_mode": "light" },
"ntp":        { "enabled": true, "timezone_offset": 0 }
```

- `motion.threshold`: tuned for the raw RGB565 watchdog; raise it if you
  use the JPEG fallback (noisier).
- `tank_monitor.trig_pin/echo_pin`: **must not** be 14/15 (SD CLK/CMD).
  Defaults are 12/13.
- `doorbell.wake_gpio`: GPIO armed with ext0 wake; `null` = wake by RST.
- `ntp.timezone_offset`: hours from UTC, fractions allowed (5.5 = IST).
  Filenames and logs use local time when set.

## Sensor tuning quick start

Filenames carry the timestamp, so a conservative recipe:
`frame_size: SVGA`, `quality: 85` for stills; `QVGA/50` for video mode;
for motion leave the watchdog at its QQVGA default and tune
`motion.threshold` by watching the logged scores.
