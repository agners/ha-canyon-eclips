# Canyon ECLIPS for Home Assistant

Unofficial Home Assistant integration for the Canyon ECLIPS bike light and power
system. It talks to the bike directly over Bluetooth LE, without the Canyon app or cloud.

Not affiliated with or endorsed by Canyon Bicycles. Tested on ECLIPS firmware 0.1.2.

## Entities

| Entity | Type | Source | Notes |
|---|---|---|---|
| Battery | sensor | advertisement | %, updated passively without connecting |
| Front light | light | connection | on/off |
| Rear light | light | connection | on/off |
| Speed | sensor | connection | km/h, measured by the bike from the hub dynamo |
| Charging | binary sensor | connection | |
| Battery voltage | sensor | connection | diagnostic |
| Battery current | sensor | connection | diagnostic; positive while charging |
| USB power | binary sensor | connection | diagnostic; charger plugged in |
| Update | button | connection | read the connection-backed values now |

### Passive by default

To avoid keeping the bike awake, the integration is **passive**: it does not poll. The
**battery level is read from the bike's Bluetooth advertisement**, so it stays current
with no connection at all.

Everything else (lights, speed, voltage, current, charging, USB) needs a connection, so
those entities are **unavailable until the first read** and then show the last known
value. A connection is opened only on demand — when you **press the Update button** or
**switch a light** — and is dropped again immediately afterwards.

Because the integration is not connected most of the time, light changes the bike makes
on its own (for example switching the lights on when the wheel starts turning) are not
reflected live; press **Update** to refresh.

## Requirements

- A **local Bluetooth adapter** on the Home Assistant host. The bike requires passkey
  pairing, which ESPHome Bluetooth proxies do not support.
- Home Assistant on Linux with BlueZ (Home Assistant OS, Supervised, or Container/Core
  with access to the system D-Bus).
- The **last 6 digits of the ECLIPS serial number**, printed on the bike's frame and on
  the Quick Start Guide. This is the Bluetooth passkey.

The bike remembers up to 3 paired devices; Home Assistant uses one of them.

## Installation

With [HACS](https://hacs.xyz): add this repository as a custom repository of type
*Integration*, install **Canyon ECLIPS** and restart Home Assistant.

Manually: copy `custom_components/canyon_eclips` into the `custom_components` folder of
your Home Assistant configuration and restart.

## Setup

With the bike in range, Home Assistant discovers it as *Canyon ECLIPS*. Choose
**Add**, enter the 6-digit passkey, and Home Assistant pairs with the bike. If it is not
discovered, use **Settings > Devices & services > Add integration > Canyon ECLIPS**.

## Known limitations

- Only what the Canyon app can do is supported: lights on/off and status. Brightness,
  light modes and "camping mode" are not available over Bluetooth as far as is known.
- The light entities control the Canyon supply's light output. The Lupine front light
  also has its own button (beam/brightness, and off via long-press) that the bike does
  not report, so the entity can differ from the actual lamp if the button is used.
- If the bike forgets the pairing, remove and re-add the integration.

## Development

```
pip install -r requirements_test.txt
pytest
```

The protocol library lives in [canyon-eclips-ble](https://github.com/agners/canyon-eclips-ble).
