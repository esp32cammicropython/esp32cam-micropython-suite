# Known Issues & Design Trade-offs

This document tracks real, current limitations. Nothing here is aspirational
marketing; if something is listed, it behaves that way in the code.

## 1. Hardware & memory limits

- **Resolution limits (classic ESP32)**: the AI-Thinker board has 4 MB of
  PSRAM. Capturing UXGA (1600x1200) or higher in raw RGB/YUV formats will
  hit Out-Of-Memory. **Always use JPEG for resolutions above QVGA.**
  Raw RGB565 is used only for the QQVGA motion watchdog (~38 KB/frame).
- **SD card `os.statvfs` quirk**: the ESP-IDF FAT32 driver can report
  suspiciously small total sizes (e.g. 2 MB). This is a known firmware
  reporting issue; read/write functionality is unaffected. The diagnostics
  page detects and flags it instead of showing a wrong number.
- **First-boot sensor stabilization**: on resolution switches the sensor
  needs ~500-800 ms. The motion app includes these delays; do not remove
  them.
- **GPIO budget (AI-Thinker)**: free pins are scarce. With the default
  1-bit SD mode: GPIO 4 = flash LED, 12/13 = free (default tank sensor /
  battery ADC pins), 14/15 = SD CLK/CMD, 2 = SD D0, 0 = boot-strap.
  GPIO 16 is reserved by PSRAM - do not use it.

## 2. Browser & file format

- **`.mjpeg` files are not `<video>`-playable in Chrome/Edge.** The
  recorder saves raw JPEG frame sequences. Download them and use VLC.
  Firefox/Safari may play them natively.
- **MJPEG stream load**: one stream is a continuous capture loop. Close a
  stream tab before requesting snapshot-heavy automation against the same
  device, or expect a lower frame rate on both.

## 3. Web server

- **No authentication.** The web UI, API, upload and reboot endpoints are
  open to anyone who can reach the device. This is fine for a home LAN;
  do not port-forward it. See [SECURITY.md](SECURITY.md).
- **OTA upload is for small files (~64 KB max).** It exists for
  `config.json`. Python code must be pushed with Thonny/`mpremote`.
- **Sync streamer is minimal by design.** The `streamer` mode (and the
  crash fallback) serves stream/snapshot/status only - no settings, no
  gallery. Use `streamer_async` or `video` for the full UI.

## 4. Networking

- **MQTT is QoS 0** (at-most-once). The client now sends credentials,
  pings on idle and retries a failed publish once, but a broker restart
  mid-publish can still drop a frame. If you need delivery guarantees,
  poll the HTTP API instead.
- **TLS without certificate verification** (webhooks and MQTT when
  `tls: true`): the device has no CA bundle, so traffic is encrypted but
  the server is not authenticated. See [SECURITY.md](SECURITY.md).
- **Deep-sleep teardown order matters**: apps that call
  `machine.deepsleep()` must `cam.deinit()` and `wifi.stop()` first
  (doorbell/tank do this). Custom apps should mirror the sequence.

## 5. Async semantics (honest version)

- With the cnadler86 firmware, capture is genuinely non-blocking.
- Without `acamera` (older firmware), the async apps still work but
  capture blocks the event loop; the server only interleaves *between*
  frames. ARCHITECTURE.md section 2 has the details.
- The motion app is deliberately synchronous: it is headless, and a
  blocking loop is simpler and cheaper there.
