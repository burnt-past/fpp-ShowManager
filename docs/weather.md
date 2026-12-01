# Weather station

Show Manager can read a **Shelly BLU WS90** (Ecowitt WS90 7-in-1) weather station
directly over **Bluetooth** — no cloud, no gateway — and act on the readings:
skip shows in high wind or rain, hold shows until it's dark, change
brightness by ambient light, or run a background effect (e.g. a twinkle once
it's dark, or a different look in the rain).

## What it reads

The WS90 broadcasts [BTHome v2](https://bthome.io) advertisements (unencrypted).
The reader decodes and merges them into one live reading:

| Reading | Notes |
|---|---|
| Wind speed / gust | shown in mph |
| Wind direction | degrees + compass |
| Rain rate | mm/h, worked out from the station's running rain total over the last ~20 min |
| Rain sensor wet | on/off — stays "wet" long after rain (dew), so prefer **rain rate** for rules |
| Ambient light | lux — your "brightness" condition (0 at night) |
| UV, temperature, humidity, pressure, battery | |

## Setup

1. The FPP box needs Bluetooth. Beelink/Intel boxes have it built in; enable the
   stack once:
   ```bash
   sudo apt update && sudo apt install -y bluez rfkill python3-bleak
   sudo rfkill unblock bluetooth && sudo systemctl enable --now bluetooth
   ```
2. **Show Manager → Weather → Station → Scan**, pick the station (it shows up as
   `SBWS-90…`), then **Save weather settings**. The reader starts automatically
   and readings appear within a minute.
3. **System → Diagnostics** shows a "Weather station" check (live / offline /
   battery).

The station must be within Bluetooth range of the box (about 10 m; walls
reduce it). Signal strength is shown under the live readings.

## Rules

Each rule is **When _reading_ is above/below _value_ → Then _action_**, with a
release condition so it doesn't flap:

- **Clears when back below/above** a clear value (defaults to the trigger value)
- **for N minutes** — it must stay clear that long before the hold lifts

Actions:

| Action | What happens while active |
|---|---|
| **Skip scheduled shows** | Scheduled shows (and their pre-show announcement/dim) don't start. Background music/effect keep running. A manual **Run Show** or kiosk **Start** still works — that's the operator override. |
| **Stop show & background** | Stops whatever is playing when the rule turns on, and holds background music/effect off. |
| **Set brightness** | Becomes the "normal" brightness everywhere (idle, show start, post-show fade). If several are active, the lowest wins. |
| **Run background effect** | Runs a `.eseq` effect or `.fseq` sequence as an overlay while the rule is active — **instead of** the scheduled background effect, or **on top of** it. Optionally only during the Background tab's effect hours. Like the scheduled effect, it stands down while a show runs, on a weather Stop, and on Disable system. |

Skip/Stop rules can also **show "paused" on the website** with a note for
visitors (e.g. "Shows paused for high winds").

Presets: **High wind**, **Rain**, **Not dark yet**, **Severe wind**, **Twilight boost**,
**After dark effect** (lux below 10 → effect on top), **Rain effect** (rain → effect
instead of the scheduled one, during effect hours).

Effect rules don't count as a *weather hold* — they don't raise the hold banner
on the Status page or pause the website. Because effects are tied to live
readings, they stop if the station goes offline (the scheduled effect resumes).

### Modes

- **Off** — readings only.
- **Monitor** — rules are evaluated and logged ("[monitor] Weather hold ON: High wind — gust 28 mph") and the Weather tab shows what *would* happen, but nothing is changed. Start here to tune thresholds.
- **Enforce** — rules act.

### If the station goes offline

If no reading arrives for the "treat as offline" time (default 5 min), every
weather hold is released and shows run normally. Weather can only ever
*prevent* a show while the station is actually reporting.

## Files

| File | Purpose |
|---|---|
| `Scripts/weather_ble.py` | Bluetooth reader daemon (started with the other daemons) |
| `ShowManagerWeather.config` | Station MAC, mode, rules (included in backups) |
| `/tmp/showmanager_weather.json` | Latest merged reading |
| `/tmp/showmanager_weather_state.json` | Current rule evaluation (UI, website) |
