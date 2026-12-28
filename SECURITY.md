# Security Notes

Read this before putting the device on any network you care about.

## What is open by design

- **No authentication anywhere.** The web UI, the REST API, snapshot/
  stream endpoints, file upload and the reboot endpoint are reachable by
  anyone who can reach the device's IP.
- `GET /api/config` returns the configuration with passwords **blanked**
  (default). Setting `httpd.expose_secrets: true` returns them verbatim -
  do not enable this on a shared network.
- The setup AP (`ESP32CAM-Setup`) is open when `wifi.ap.password` is
  empty. Set a WPA2 password in `config.json` if the AP is ever enabled.
- Deleting files is POST-only now, but still unauthenticated.

## What this means in practice

- Home LAN: acceptable for a hobby camera. The device can be rebooted and
  its config read (without passwords) by any LAN user.
- Internet: **do not port-forward.** If you must reach it remotely, put it
  behind a VPN or an authenticating reverse proxy you control.
- Shared/hotel/office networks: treat the device as public.

## MQTT and webhooks

- MQTT credentials from `config.json` are now actually sent to the broker
  (previously they were read but never transmitted). Use broker auth.
- TLS (webhook or MQTT with `tls: true`) encrypts traffic but does **not**
  verify the server certificate: the device has no CA bundle and the
  suite does not ship one (RAM constraints). A man-in-the-middle with
  network control could present their own certificate. If that threat
  model matters, keep these endpoints inside a trusted network segment.

## Secrets in the repository

- The shipped `config.json` contains **no secrets**: empty SSID/password.
- If you keep real credentials in a local copy, keep it out of git
  (`config.local.json` is in `.gitignore`).

## Reporting

This is a hobby-grade project. There is no security release process; if
you find a vulnerability, open an issue with reproduction steps that do
not include real credentials or private network details.
