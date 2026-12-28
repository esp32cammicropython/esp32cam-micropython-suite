# Installation Guide

This guide walks through flashing the required firmware and uploading the
MicroPython files to an AI-Thinker ESP32-CAM.

## 1. Flash the required firmware

This suite **requires** the modern `cnadler86/micropython-camera-API`
firmware. Older builds (e.g. the 2022 lemariva fork) will not work - the
API differs.

Firmware project: <https://github.com/cnadler86/micropython-camera-API>
(releases contain precompiled board images; `AI_THINKER` is a supported
board, and the project targets MicroPython v1.29 / ESP-IDF 5.5.x).

### Option A: Web flasher

1. Go to <https://esp.huhn.me/>.
2. Connect the ESP32-CAM through a reliable USB-to-serial adapter
   (GPIO 0 pulled LOW puts the board into boot mode).
3. Select the AI-Thinker ESP32-CAM profile and pick the `AI_THINKER`
   `.bin` from the cnadler86 releases page.
4. Flash.

### Option B: Command line (esptool)

1. Download `firmware-ESP32_GENERIC_AI_THINKER-*.bin` from the
   [cnadler86 releases page](https://github.com/cnadler86/micropython-camera-API/releases).
2. Boot mode: hold GPIO 0 to GND, press RST, release GPIO 0.
3. Erase and flash (erase is **required** when switching firmware):

```bash
esptool.py --chip esp32 --port /dev/ttyUSB0 erase_flash

esptool.py --chip esp32 --port /dev/ttyUSB0 --baud 460800 \
  write_flash -z 0x1000 firmware-ESP32_GENERIC_AI_THINKER-*.bin
```

> The flash offset differs by board build; check the release notes of the
> exact `.bin` you downloaded if the device fails to boot.

## 2. Upload the code

Upload to the device filesystem **exactly** as laid out in
[FILE_STRUCTURE.md](FILE_STRUCTURE.md):

- `boot.py`, `main.py`, `config.json` to the root (`/`)
- the `apps/` folder (8 files)
- the `lib/esp32cam/` folder (16 files)

Do **not** upload `tests/`, `tools/`, the `.github/` folder or the `.md`
docs - they are for development and GitHub only.

Recommended tools:

- **Thonny** (easiest): Tools -> Options -> Interpreter -> MicroPython
  (ESP32), then upload files/folders.
- **mpremote**:

```bash
mpremote cp -r apps lib/esp32cam :/
mpremote cp main.py boot.py config.json :/
```

> The web UI upload endpoint is limited to ~64 KB and intended for
> `config.json`-sized files only. Python code goes in with Thonny or
> `mpremote`.

## 3. Configure

Two ways, both work:

- **Setup portal (default)**: `config.json` ships with an empty
  `wifi.sta.ssid`. On first boot the device starts an AP named
  `ESP32CAM-Setup`. Join it and open `http://192.168.4.1`, then set SSID,
  password and mode on the Settings page. The device saves and reboots.
  (In `ap` mode, use the simple Setup page; the full Settings page is
  available once the device is in `streamer_async`/`video` mode.)
- **Manual**: edit `config.json` before uploading - see
  [CONFIGURATION.md](CONFIGURATION.md). Leave `wifi.sta.ssid` empty to
  keep the setup-portal behavior.

## 4. Reboot and verify

1. Press RST.
2. Watch the serial console (Thonny terminal or
   `mpremote connect /dev/ttyUSB0`): after WiFi connects it prints the IP.
3. Open `http://<that-ip>/` in a browser.
4. If something is off, run the diagnostic on the device:
   `import check_camera_api` (file lives in `tools/`).

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Camera init failed on boot | wrong firmware flashed - see step 1 |
| Flash LED strobes after boot | camera init failed; check firmware + ribbon cable |
| No IP in serial console | wrong WiFi credentials; device falls back to the `ESP32CAM-Setup` AP |
| SD card "Not mounted" in diagnostics | card must be FAT32; check `sd.*` settings |
| Browser shows a broken/cut-off page | firmware older than the one this suite requires |
