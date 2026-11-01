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
- **Illuminance calibration factor**: the white front skin dims the BH1750; set factor = reference lux / Sniffy lux.
- **CO2 trend** sensor (ppm per 10 min) and **CO2 trend arrow threshold** (display arrow ↑ ↓ →).
- **Display pause when room is empty**: stops e-paper refreshes after "Empty" is shown, until someone returns.
- **Radar** (LD2410C): presence timeout, max move/still gate, distance resolution, read settings; per-gate thresholds are disabled by default — enable them while tuning a room.
- Diagnostics: Wi-Fi signal, ESP32 temperature, last reset reason, ESPHome version.
