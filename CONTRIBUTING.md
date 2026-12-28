# Contributing

## Development setup

The suite targets MicroPython on the ESP32-CAM, but the parts that matter
most (config, quality mapping, MQTT packet building, page encoding) are
importable and testable on a normal CPython host - no hardware needed.

```bash
# run the host test suite (same as CI)
python -m unittest discover -s tests -v

# syntax-check everything
python -m compileall -q apps lib tools main.py boot.py
```

The lib modules guard their firmware imports, so `esp32cam.camera`,
`esp32cam.config`, `esp32cam.mqtt`, `esp32cam.utils`,
`esp32cam.ha_discovery` and `esp32cam.httpd` import cleanly on the host.
Modules that need the device (`network`, `machine` at import time) are
only AST-parsed, not imported, by the tests.

## Ground rules

1. **Honest docs.** If you change behavior, update the relevant `.md`
   file in the same change. Claims like "100% reliable" or "production
   ready" are not welcome without evidence; KNOWN_ISSUES.md is the place
   for real limits.
2. **Config keys live in DEFAULTS** (`lib/esp32cam/config.py`) and in
   CONFIGURATION.md. A key that is never read anywhere is a bug - it
   confuses users (the previous release had 38 of them).
3. **Byte-safe HTTP.** Any HTML/JSON you send must get its
   `Content-Length` from the encoded bytes, never from `len(str)`.
4. **No duplicate files.** One implementation per concept; there is no
   "bkp alternate".
5. **Single fallback path.** Apps must not implement their own crash
   fallback; main.py owns that.
6. **Keep the import guards.** Device modules must import on a host
   without the firmware so the test suite keeps working.

## Testing on hardware

Run `tools/check_camera_api.py` on the device first; it prints which
camera modules and methods your firmware exposes. Then exercise the
app mode you touched and watch the serial log - the suite logs mount
choices, quality values and MQTT connections explicitly.

## Pull requests

- One logical change per PR.
- CI (`.github/workflows/static-tests.yml`) must pass: compileall +
  unittest on Python 3.10 and 3.12.
- Update FIXES.md only for behavior changes users can observe.
