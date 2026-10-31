# Home Assistant notes

Entities (names depend on `friendly_name`): CO2, Temperature, Humidity, Illuminance, Presence, Moving/Still target, distances, CO2 high, config numbers.

## Occupancy statistics
Use a `history_stats` sensor on the Presence binary sensor (e.g. hours per day).

## Ventilation example (replace entity IDs; generic sketch, untested)
```yaml
automation:
  - alias: "Ventilation boost on high CO2"
    triggers:
      - trigger: numeric_state
        entity_id: sensor.sniffy_co2
        above: 900
        for: "00:05:00"
    actions:
      - action: fan.set_preset_mode
        target: { entity_id: fan.hrv }
        data: { preset_mode: high }
  - alias: "Ventilation back to normal"
    triggers:
      - trigger: numeric_state
        entity_id: sensor.sniffy_co2
        below: 700
        for: "00:10:00"
    actions:
      - action: fan.set_preset_mode
        target: { entity_id: fan.hrv }
        data: { preset_mode: normal }
```
## Optional: pressure compensation from HA
Import a HA pressure entity into the device and pass it to the SCD40's `ambient_pressure_compensation_source` (replaces the fixed altitude).
