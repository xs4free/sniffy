# Sniffy firmware (ESPHome)

## Provisioning and updates (made for ESPHome)
- **No credentials in this repo.** `wifi:` has no SSID/password: the user provisions the network with **improv** (Bluetooth via
  the ESPHome app / esp-web-tools, or over the USB serial line). `api:` has no encryption key and `ota:` no password.
- **Taking control:** the ESPHome dashboard imports `esphome/sniffy.yaml` through `dashboard_import`
  (`package_import_url: github://xs4free/sniffy/esphome/sniffy.yaml@main`, imported as a package so the substitutions stay editable).
- **Updates:** `update: platform: http_request` reads
  `https://github.com/xs4free/sniffy/releases/latest/download/manifest.json`, which the release job in
  `.github/workflows/esphome-ci.yml` writes for every `v*` tag (together with `sniffy-ota.bin`). Home Assistant then shows a
  "Firmware" entity with the new version and installs it.
- Want your own API key / OTA password / Wi-Fi anyway? Add them to your local copy **after** taking control
  (`esphome/secrets.yaml.example` shows the keys). The CI rejects a `!secret`, `password:` or `psk:` in the published files.
