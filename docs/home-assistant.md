# Home Assistant notes

Entities (names depend on `friendly_name`): CO2, Temperature, Humidity, Illuminance, Presence, Moving/Still target, distances, CO2 high, config numbers.

## Occupancy statistics
Use a `history_stats` sensor on the Presence binary sensor (e.g. hours per day).

## Ventilation (WTW/HRV) blueprint
`homeassistant/blueprints/automation/sniffy_ventilation.yaml` — boost the ventilation on high CO₂, back to normal when it is low again,
with hysteresis, minimum durations and (optional) presence: a lower threshold while someone is in the room, and only back to
normal when the room is empty. The boost/normal **actions are yours to choose**, so it works with any WTW integration.

Import: *Settings → Automations & scenes → Blueprints → Import blueprint* and paste
`https://github.com/xs4free/sniffy/blob/main/homeassistant/blueprints/automation/sniffy_ventilation.yaml`
(the repository must be public for this; until then copy the file to `config/blueprints/automation/sniffy/`).

Validated with Home Assistant 2026.10 `check_config` (with and without a presence sensor; a wrong input is rejected).

## Pressure compensation from HA (built in)
Set `pressure_entity` in `esphome/sniffy.yaml` to any HA sensor in **hPa** (weather integration, a barometer elsewhere in the house).
`packages/pressure.yaml` feeds it to the SCD40. Missing/unavailable/out-of-range values are ignored and the fixed `altitude_m` is used.

## Calibration and tuning entities (config category)
- **Temperature offset** (°C, applies to the SHT40, default 0): compare with a reference after ≥ 1 h with the cover closed; humidity is corrected with it (Magnus formula).
- **Illuminance calibration factor**: the BH1750 looks through the open Ø5 light hole in the front wall, so its reading is close to the real value (factor ≈ 1). Calibrate against a reference lux meter if you want: set factor = reference lux / Sniffy lux (it also compensates a module that sits slightly off-centre under the hole).
- **CO2 trend** sensor (ppm per 10 min) and **CO2 trend arrow threshold** (display arrow ↑ ↓ →).
- **Display pause when room is empty**: stops e-paper refreshes after "Empty" is shown, until someone returns.
- **Display clock** (select: Off / Date and time / Date / Time; **default: Date**) and **Display clock interval** (minutes, 1–60, default 5): top right, at the height of the room name, from Home Assistant's time. *Date* = weekday + date (e.g. `Mon 10-11`, English weekday abbreviations); *Date and time* = `10-11 21:15`; *Time* = `21:15`. With *Date* the display redraws only when the day changes (about 1 refresh a day for the clock). With a time shown it redraws every N minutes *on the clock* (with 5: at :00, :05, :10 …), so the time can be up to N−1 minutes late; any other refresh shows the exact time. That is about 290 clock refreshes a day instead of 1,440 (panel wear, see below). A clock refresh bypasses `min_refresh_s`, but not the dark mode or the empty-room pause; *Off* removes it (then `min_refresh_s` limits the refresh rate again). While Wi-Fi/HA is down the clock keeps running on the ESP's own time and moves left of the "connection lost" symbol. A device that already stored another choice keeps it.
- **Display sleep in the dark** (switch, default on) and **Display dark threshold** (lx, default 1): no refreshes while the illuminance is below the threshold; the display redraws immediately when the lights come on (also when the room is empty and paused). The first frame after it gets dark is still drawn, with a **moon icon** (`mdi:weather-night`, top slot of the right column) to show the screen is asleep because it is too dark; the moon disappears on the next redraw when the light returns.
- **Display refresh CO2 / temperature / humidity delta** (defaults 25 ppm, 0.2 °C, 1 %): a refresh only happens when a value moved at least this much since the last one (or presence, trend, Wi-Fi or an alert changed). Partial refreshes, a full one every 10 (`full_update_every`), plus a full refresh whenever the layout changes shape (first CO₂ value, another number of CO₂ digits, alert cells coming or going, a different text length for temperature/humidity) because partial updates leave ghosts of the previous pixels. `min_refresh_s` (substitution, default 120 s) is the shortest time between two refreshes and **Display max refresh interval** the longest.
- **Alerts:** three switches choose which cells may invert (white on black) when their value leaves its healthy range: **CO2 alert on display** (default on), **Humidity alert on display** (default on) and **Temperature alert on display** (default **off**: an inverted temperature rarely helps). The ranges are numbers: **CO2 ventilate alert level** (default 1000 ppm), **Temperature alert minimum/maximum** (18 / 26 °C) and **Humidity alert minimum/maximum** (30 / 70 %). A switched-off cell never inverts and never triggers a refresh.
- **Diagnostics:** sensors **Display refreshes** (total, survives reboots) and **Display refreshes today** (resets at midnight, needs the time from Home Assistant).
- **Radar** (LD2410C): presence timeout, max move/still gate, distance resolution, read settings; per-gate thresholds are disabled by default — enable them while tuning a room.
- Diagnostics: Wi-Fi signal, ESP32 temperature, last reset reason, ESPHome version.


## E-paper fonts
The display uses the **3D PixelFonts** by mcer12 (MIT) from `esphome/fonts/`: outlined letters with a drop shadow, crisp at native size. `pixelfont_3d_condensed_21x11_bold` scaled 3× for the CO₂ number (72 px tall, 42 px per digit, up to 4 digits), `pixelfont_3d_extended_latin_21x11_bold` (`font_val`, 24 px glyphs) for the temperature and humidity values, `pixelfont_3d_extended_latin_13x7_semibold` for the "warming up..." text, `pixelfont_3d_extended_latin_9x5_thin` for the room name, the date and the "ppm" unit. ESPHome ignores `size:` for BDF files. The fonts have no symbols, so the indicators are **Material Design Icons** (`esphome/icons/`): `mdi:thermometer` and `mdi:water` (24 px) in front of the temperature and humidity values, and `mdi:arrow-top-right-bold-box-outline` / `mdi:arrow-right-bold-box-outline` / `mdi:arrow-bottom-right-bold-box-outline` for a rising / steady / falling trend: 32 px for CO₂ (above the unit) and 24 px (`trend-*-small.png`) between the temperature/humidity icon and the value; `mdi:motion-sensor` (present) / `mdi:account-off-outline` (empty) in the right column at y 50 (32 px), with the top slot of that column (y 14, 32 px) for `mdi:weather-night` (screen asleep because it is dark) or the connection icons (no Wi-Fi / no HA). The radar's "Moving target" and "Still target" binary sensors are diagnostic only and disabled by default (the moving flag jitters every few seconds and floods the HA log); the display and the pause use "Presence" (`has_target`). The icons are committed as 1-bit PNGs; `esphome/icons/make_icons.py` regenerates them (any other size or icon: edit the table in the script; licence: `icons/LICENSE-MDI.txt`). `esphome/fonts/scale_bdf.py` makes the scaled font (`python3 scale_bdf.py in.bdf out.bdf 3`), and `hardware/tools/render_display.py` redraws the preview images in `docs/images/` with the real fonts. Other sizes and the plain (non-3D) variants are in the [PixelFonts repo](https://github.com/mcer12/PixelFonts) (`bdf/`). Accented lowercase letters work for the room name; capitals with accents are not in the fonts.

## How many refreshes can the display take?
E-paper makers typically rate a panel for about 1,000,000 full refreshes (check your panel's datasheet; partial refreshes are not clearly rated) and advise no faster than one refresh every few minutes plus a full refresh at least daily. Worst case at one refresh a minute (1,440 a day) that is about 2 years; at the default clock interval of 5 minutes it is several times longer, and the dark mode and the empty-room pause reduce it further. Signs of wear: ghosting that a full refresh no longer clears, grey instead of black, patchy background, dead lines or pixels. Watch the **Display refreshes** and **Display refreshes today** sensors.

## Symbols on the display
![all symbols the display can show](images/display-icons.png)

- **Trend / presence / temperature / humidity:** Material Design Icons (see above).
- **Right column, top slot** (x 216, y 14; 32 px):
  - `mdi:wifi-off`: **no Wi-Fi**;
  - `mdi:home-assistant` with a slash: Wi-Fi is up but **Home Assistant is not reachable** (the ESPHome API connection is down);
  - `mdi:weather-night` (moon, `images/display-dark-example.png`): the screen is **asleep because it is dark**
    (*Display sleep in the dark* + illuminance below *Display dark threshold*). It is drawn on the frame for the moment the
    room gets dark and goes away on the first redraw after the light returns; if the moon is there while you think the room
    is light enough, check **Illuminance** and the threshold;
  - Nothing: both connections are up and the room is light. Sniffy talks to Home Assistant over the ESPHome API and does not
    use MQTT, so there is no MQTT symbol.
  A change of this state triggers a refresh. Examples: `images/display-nowifi-example.png`, `images/display-noha-example.png`,
  `images/display-dark-example.png`.
- **Presence** (`mdi:motion-sensor` / `mdi:account-off-outline`) at x 216, y 50. The radar's *Moving target* and *Still target*
  sensors are diagnostic only and disabled by default (the moving flag jitters every few seconds); *Presence* (`has_target`) is
  what the icon and the empty-room pause use.
- `docs/images/display-icons.png` is made by `hardware/tools/render_display.py`.

## API and OTA encryption
The published config has no key (made-for-ESPHome: no secrets in the repo), so the Device Builder shows **Not encrypted** and the
API (port 6053) is plaintext. Click that badge → **Enable encryption**: the dashboard generates a key, stores it in `secrets.yaml`
and adds `api: encryption: key:` to your own device YAML. Install, then update the ESPHome integration in Home Assistant
(device → ⋮ → *Reconfigure*, paste the key — **Show encryption key** in the dashboard). With an API key the firmware also offers
Noise-encrypted OTA (ESPHome 2026.9+); to *require* it, extend the package's OTA block in your own YAML:
```yaml
ota:
  - platform: esphome
    id: !extend ota_esphome
    encryption:
```
(a bare `encryption:` inherits the API key). ESPHome's plaintext OTA fallback for a device without a key is removed in 2027.3.
