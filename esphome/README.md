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

## API and OTA encryption (after taking control)

The published config has no key, so the Device Builder shows **Not encrypted** and the API (port 6053) is plaintext.

1. **API encryption:** click the **Not encrypted** badge (it jumps to the API section) → **Enable encryption**. The dashboard
   generates a key, stores it in `secrets.yaml` and adds to your own device YAML:
   ```yaml
   api:
     encryption:
       key: !secret <name the wizard chose>
   ```
   (by hand: `openssl rand -base64 32` and `key: "<that>"` or a `!secret`). Install the firmware, then give Home Assistant the same
   key: *Settings → Devices & services → ESPHome → your device → ⋮ → Reconfigure* (the key is under **Show encryption key** in the
   Device Builder). The entities keep their history.
2. **Require encrypted OTA:** from ESPHome 2026.9 the firmware offers Noise-encrypted OTA with that same API key. To *require* it
   (no plaintext fallback), extend the package's OTA block in your own YAML:
   ```yaml
   ota:
     - platform: esphome
       id: !extend ota_esphome
       encryption:
   ```
   A bare `encryption:` inherits the API key; no OTA password is needed. ESPHome's plaintext OTA fallback for a device that does
   not offer encryption yet is **removed in 2027.3**: the first install after adding the key may still use it once (with a
   warning); after that the device offers encryption and every upload is encrypted.

`esphome/secrets.yaml.example` has the same snippets. The CI rejects a `!secret`, `password:` or `psk:` in the published files.
