# Configuration Reference

All settings are JSON files in `/home/fpp/media/config/`. The plugin's tabs write them and the daemons read them — the scheduler picks up changes within about a minute without a restart. You can edit them directly if needed.

The plugin also writes a few coordination files under `/tmp` (see [How the parts talk](#how-the-parts-talk)); those are not configuration and should not be edited.

---

## ShowManagerHardware.config — Hardware

Managed by the **Hardware** tab. Also seeds the XR18 bridge.

```json
{
  "mixer_ip":      "192.168.1.50",
  "fader_channel": 1,
  "show_level":    0.75,
  "idle_level":    0.0,
  "announce_ch":     3,
  "announce_vol":    0.75,
  "announce_device": "default"
}
```

| Key | Type | Default | Description |
|---|---|---|---|
| `mixer_ip` | string | `192.168.0.1` | IP address of the XR18 |
| `fader_channel` | int | `1` | XR18 music channel synced with FPP volume |
| `show_level` | float | `0.75` | Music fader level applied when a show starts |
| `idle_level` | float | `0.0` | Music fader level applied after a show ends |
| `announce_ch` | int | `3` | XR18 channel held at a fixed level for a separate announcement source |
| `announce_vol` | float | `0.75` | Fader level (0–1) held on the announcement channel |
| `announce_device` | string | `default` | ALSA device announcements play to (mono). Point at a separate device (a USB adapter into a mixer line input) to give announcements their own channel — see [announcements.md](announcements.md#announcements-on-their-own-mixer-channel) |

> Ducking settings (`duck_level`, `duck_fade_secs`) live in the Announcements config, below.

Older installs may have a legacy `ShowManager.config` with `xr18_ip`/`music_ch1`/`music_ch2` — it is read as a fallback only.

---

## ShowManagerSchedule.config — Calendar

Managed by the **Schedule** tab. One `entries` array (one-off shows and blackouts) plus a `rules` array (repeating shows).

```json
{
  "entries": [
    { "id": "e_abc", "date": "2026-12-14", "type": "show", "time": "19:30",
      "playlist": "Main Street Magic" },

    { "id": "e_def", "date": "2026-12-14", "type": "show", "time": "21:00",
      "playlists": ["Show A", "Show B"] },

    { "id": "e_ghi", "date": "2026-12-24", "type": "blackout" },

    { "id": "e_jkl", "date": "2026-12-25", "type": "blackout",
      "start_time": "22:00", "end_time": "23:00" }
  ],
  "rules": [
    { "id": "r_1", "playlist": "Main Street Magic",
      "days": [5, 6], "window_start": "19:00", "window_end": "22:00",
      "interval_mins": 30, "start_date": "2026-11-28", "end_date": "2026-12-31" }
  ]
}
```

### Show entries

| Key | Description |
|---|---|
| `type` | `"show"` |
| `date` | `YYYY-MM-DD` |
| `time` | `HH:MM` (24-hour) |
| `playlist` | FPP playlist to start; **or** |
| `playlists` | list of playlists that rotate — a different one each time the slot fires (state in `ShowManagerRotation.config`) |

### Blackout entries

| Key | Description |
|---|---|
| `type` | `"blackout"` |
| `date` | `YYYY-MM-DD` |
| `start_time` / `end_time` | optional `HH:MM` range. Omit both for a whole-day blackout. |

A blackout is the venue's **quiet hours**: it suppresses shows and background **music** (audio), but background **lighting effects keep running**.

### Repeating rules

| Key | Description |
|---|---|
| `playlist` / `playlists` | same as show entries |
| `days` | day-of-week list, `0`=Sun … `6`=Sat |
| `window_start` | first show time `HH:MM` |
| `window_end` | optional — with `interval_mins`, generates shows across the window |
| `interval_mins` | optional — spacing between generated shows |
| `start_date` / `end_date` | active date range |

Rules are expanded into virtual show entries per day; you don't edit them by hand.

---

## ShowManagerBackground.config — Background music & effects

Managed by the **Background** tab. Two independent daily windows.

```json
{
  "music":  { "enabled": true,  "playlist": "Ambient Mix",
              "start": "16:00", "end": "23:00", "level": 0.4 },
  "effect": { "enabled": true,  "effect": "Standby-V2", "type": "fseq",
              "start": "17:00", "end": "05:00" }
}
```

| Key | Description |
|---|---|
| `music.enabled` | loop the background playlist during its window |
| `music.playlist` | FPP playlist (audio) to loop when idle |
| `music.start` / `.end` | daily window `HH:MM`; equal start & end = all day |
| `music.level` | float (0–1) or omitted | music fader level while background music plays; blank/omitted leaves the fader at the idle level |
| `effect.enabled` | run the background overlay during its window |
| `effect.effect` | name of the `.eseq` effect or `.fseq` sequence |
| `effect.type` | `"eseq"` or `"fseq"` (selects the FPP command used) |
| `effect.start` / `.end` | daily window `HH:MM`; windows may cross midnight |

Background music plays only when FPP is idle (never over a show) and is silenced by blackouts. The effect is an overlay: suppressed only while a show runs, but it keeps running through blackouts. Both stand down on a system disable. A manual **Stop** only ends the current playback — background then resumes per its schedule.

For backward compatibility, an old `background_playlist` in the Announcements config is treated as an always-on music window until this file is configured.

Weather rules can add or swap background effects while active (Weather tab → *Run background effect*); see [weather.md](weather.md).

---

## ShowManagerLocks.config — Fixture locks

Managed by the **Fixtures** tab; see [fixtures.md](fixtures.md).

```json
{ "locks": [ {
  "id": "l1", "enabled": true, "name": "Tree floods",
  "days": [0,1,2,3,4,5,6],
  "start": { "type": "sunset", "offset": -10 },
  "end":   { "type": "time", "time": "23:00" },
  "start_date": "", "end_date": "",
  "kind": "fill", "models": ["Tree Floods"], "color": "#FFFFFF", "state": "Enabled",
  "on":  { "command": "Overlay Model Fill",  "args": ["Tree Floods", "Enabled", "#FFFFFF"] },
  "off": { "command": "Overlay Model State", "args": ["Tree Floods", "Disabled"] },
  "release_in_show": false, "reapply": false
} ] }
```

| Key | Description |
|---|---|
| `days` | weekdays the window **starts** on, `0`=Sun … `6`=Sat (`[]` = never) |
| `start` / `end` | `{type: "time", time: "HH:MM"}` or `{type: "sunset"\|"sunrise"\|"dusk"\|"dawn", offset: ±minutes}`; an end at or before the start runs past midnight; equal = all day |
| `start_date` / `end_date` | optional `YYYY-MM-DD` range (blank = every week) |
| `kind` | `"fill"` (models + color; on/off derived) or `"command"` (any FPP command in `on` / `off`) |
| `release_in_show` | turn off while a show runs, back on after |
| `reapply` | re-run the on command every minute while active |

---

## ShowManagerHome.config — Panel on FPP's home page

`{ "panel": true }` shows a Show Manager panel at the top of FPP's own home
page; missing or `false` leaves the page alone. Set by **System → FPP Home
Page**.

FPP has no official way for a plugin to add to that page. `menu.inc`, which FPP
includes in every page's menu, adds `home.php` (a script) on the home page only,
and that draws the panel from `ajax.php?action=home_status`. If Show Manager
doesn't answer, no panel is added. If a future FPP version changes how plugin
menus work, the panel may stop appearing; nothing else depends on it.

---

## ShowManagerAnnouncements.config — Announcements, ducking & lighting

Managed by the **Announcements** tab.

```json
{
  "duck_level": 0.25,
  "duck_fade_secs": 2.0,
  "gain_db": 6.0,
  "max_duration_secs": 300,
  "pre_show_brightness": 20,
  "normal_brightness": 100,
  "pre_show_fade_secs": 30,
  "fade_anchor_mins": "1",
  "pre_show": [
    { "mins_before": 5, "file": "preshow_5min.mp3" },
    { "mins_before": 1, "file": "countdown.mp3" }
  ],
  "daytime": {
    "enabled": true, "start": "10:00", "end": "18:00", "interval_mins": 20
  }
}
```

| Key | Type | Default | Description |
|---|---|---|---|
| `duck_level` | float | `0.25` | Fader level music drops to during an announcement |
| `duck_fade_secs` | float | `2.0` | Duration of the duck fade down/up |
| `gain_db` | float | `6.0` | Software volume boost on announcement audio (6 dB ≈ 2×) |
| `max_duration_secs` | int | `300` | Playback is killed if it runs longer than this |
| `pre_show_brightness` | int | `20` | Brightness the pre-show fade dims to (0–200) |
| `normal_brightness` | int | `100` | Brightness snapped to at show start |
| `pre_show_fade_secs` | int | `30` | Duration of the pre-show brightness fade |
| `fade_anchor_mins` | string | `""` | `""` = fade starts the fade time before the show; a number = fade starts when the pre-show announcement at that `mins_before` begins |
| `pre_show` | array | `[]` | `{mins_before, file}` rows; `file` may be a bare name or an absolute path |
| `daytime.enabled` | bool | `false` | Random daytime announcements on an interval |
| `daytime.start` / `.end` | string | `10:00`/`18:00` | Daytime window (HH:MM) |
| `daytime.interval_mins` | int | `20` | Minimum minutes between daytime announcements |

**Pre-show brightness fade:** brightness eases from `normal_brightness` down to `pre_show_brightness` over `pre_show_fade_secs`, holds dim until show time, then — after the background overlay effect is stopped — snaps back to `normal_brightness` as the show begins. The fade begins either `pre_show_fade_secs` before the show, or (if `fade_anchor_mins` is set) when that pre-show announcement plays. Requires the [fpp-brightness](https://github.com/FalconChristmas/fpp-brightness) plugin; no-ops without it.

---

## ShowManagerOverrides.config — Disable override

Written by the **kiosk** (and the "Disable system" controls). Empty when the system is enabled.

```json
{ "disabled_until": "2026-12-25T04:00:00" }
```

While `disabled_until` is in the future, the scheduler skips shows, background music, and background effects. It clears itself when the time passes or when re-enabled.

---

## ShowManagerRotation.config — Rotation state

**Auto-managed — do not edit.** Tracks which entry in a `playlists` rotation fires next.

```json
{ "rotations": { "Show A,Show B": { "next_index": 1 } } }
```

The key is the comma-joined playlist list. Delete a key (or the file) to reset a rotation to the first playlist.

---

## ShowManagerDropbox.config — Dropbox backup

Managed by the **System** tab (Dropbox Backup). Holds the credentials for uploading backups to Dropbox. Written mode `0600`, and **never included in a backup bundle** (so the secret/token don't leave the Pi in a downloadable or uploaded backup).

```json
{
  "app_key": "abcd1234efgh",
  "app_secret": "…",
  "refresh_token": "…",
  "folder": "/ShowManager",
  "auto": true,
  "last_backup": "2026-07-17T04:00:03-07:00"
}
```

| Key | Description |
|---|---|
| `app_key` / `app_secret` | Your Dropbox app's key and secret (scoped app, `files.content.write`) |
| `refresh_token` | Long-lived token obtained via the one-time authorize step; exchanged for a short-lived access token per upload |
| `folder` | Dropbox path backups are written to (relative to an app-folder app) |
| `auto` | When true, the scheduler uploads a backup once daily after 04:00 |
| `last_backup` | Timestamp of the last successful upload (auto-set) |

**Setup:** create a Dropbox app at [dropbox.com/developers](https://www.dropbox.com/developers/apps), paste its App key & secret on the System tab, click **Authorize** (approve, copy the code Dropbox shows), paste the code, **Connect**. Requires outbound HTTPS from the Pi.

---

## ShowManagerPublish.config — Website link

Managed by the **System** tab (Website Link). Configures publishing the public schedule feed to an external website. Written mode `0600`, and **never included in a backup bundle** (so the upload auth token doesn't leave the box). This file ships empty — no hostnames or credentials are baked into the plugin; everything here is entered by the operator.

```json
{
  "feed_key": "9f2c…",
  "feed_server": true,
  "feed_port": 8088,
  "paused": false,
  "status_note": "",
  "allow_origin": "",
  "events": [
    { "name": "Opening Night", "when": "2026-11-27T18:00", "label": "", "desc": "The plaza lights up for the first time." }
  ],

  "enabled": false,
  "url": "https://your-host.example/upload/schedule.json",
  "method": "PUT",
  "auth_header": "Authorization",
  "auth_value": "Bearer …",
  "interval_mins": 5,
  "last_publish": "2026-11-20T17:05:00-08:00",
  "last_status": "ok"
}
```

**Primary path — the site pulls the feed:**

| Key | Description |
|---|---|
| `feed_key` | Unguessable token required on the feed URL (`&key=…`). The site's proxy sends it on a server-to-server fetch, so it never reaches a visitor's browser. Leave empty to serve the feed unauthenticated (not recommended). URL-safe chars only |
| `feed_server` | When true, the scheduler daemon runs a **localhost-only** HTTP server that returns *only* the feed. Point a tunnel at it so the tunnel can't reach FPP's admin. Its only upstream call is the one read-only feed action, hardcoded — a caller can't steer it elsewhere |
| `feed_port` | Port for that server on `127.0.0.1` (default `8088`). Changing it restarts the server within ~15s |
| `paused` / `status_note` | Flip the site to its paused banner and show a note (e.g. "Shows paused for high winds"). The site is also paused automatically while the system is disabled |
| `allow_origin` | `Access-Control-Allow-Origin` on the feed. Empty by default (no header) — CORS isn't needed for a server-to-server pull; set it only if a browser fetches the feed directly |
| `events` | Optional special-event cards. Each has a `name`, a `desc`, and either a `when` (datetime → ISO `iso` + human `date`) or a free-text `label` for open-ended entries like "All season". Some sites render these; others ignore them |

**Alternative path — the plugin pushes to a static host** (used only if your site serves its own copy instead of pulling):

| Key | Description |
|---|---|
| `enabled` | When true, the scheduler pushes the feed to `url` every `interval_mins` |
| `url` | Where to upload the feed on your static host |
| `method` | `PUT` or `POST` — how your host accepts the upload |
| `auth_header` / `auth_value` | Header sent with the upload; `auth_value` is write-only — the UI never reads it back |
| `interval_mins` | Auto-publish period, 1–1440 minutes |
| `last_publish` / `last_status` / `last_error` | Result of the last push (auto-set) |

The feed (the contract with the website) is served read-only at
`plugin.php?plugin=fpp-ShowManager&page=ajax.php&nopage=1&action=public_schedule[&key=…]`
with `Cache-Control: public, max-age=60`. See
[website-integration.md](website-integration.md) for the response shape and how
to expose only this path via a tunnel without putting the box on the internet.

---

## How the parts talk

Show Manager is several separate programs, not one. They never call each other's
functions. They talk through **FPP's HTTP API**, **AJAX requests**, and small
**files in `/tmp`**, so a change to one of these channels can break a part that
looks unrelated in the code. These channels are the plugin's internal contract.

```
 Browser                PHP (Apache)                 Python daemons                    FPP
 ───────                ────────────                 ──────────────                    ───
 app.php ─┐                                     ┌─ show_scheduler.py ──HTTP──▶ fppd API
 kiosk.php┼─ AJAX ──▶ ajax.php ── /tmp files ──┼─ xr18_bridge.py ──OSC/UDP──▶ XR18 mixer
          │              │  ▲                  └─ weather_ble.py ◀─Bluetooth── WS90 station
          │              │  └──── HTTP 127.0.0.1 ── feed server (in show_scheduler.py)
          │              └──HTTP──▶ fppd API (effects, models, commands)
 FPP boot ── scripts/postStart.sh ── scripts/restart_daemons.sh ── starts all three daemons
```

### Requests that cross from the UI to a daemon

| Action | Path |
|---|---|
| **Run Show** (Status tab, kiosk Start) | `runShow()` in `app.php` → `ajax.php?action=trigger_show` → writes `/tmp/showmanager_run_now` → `_runnow_loop()` in `show_scheduler.py` reads and deletes it → `_run_show()` (full show pipeline) |
| **Music level slider** | `ajax.php?action=set_music_level` → OSC straight to the mixer, and writes `/tmp/xr18_current_fader` so the scheduler restores that level after ducking for an announcement |
| **Save any settings tab** | `ajax.php` writes `ShowManager*.config` → the daemons re-read their config file each loop (no restart needed) |
| **Restart / import a backup** | `ajax.php` → `scripts/restart_daemons.sh` (kill-first, then start all daemons) |
| **Website feed** | the tunnel hits the feed server on `127.0.0.1:<feed_port>` inside `show_scheduler.py` → it fetches `ajax.php?action=public_schedule` over localhost → JSON back out |

### Runtime files (`/tmp`)

Not configuration: coordination state, safe to delete while the daemons are stopped.

| File | Written by | Read by | Purpose |
|---|---|---|---|
| `showmanager_run_now` | `ajax.php` (`trigger_show`) | `show_scheduler.py` (`_runnow_loop`) | A Run Show request; deleted once consumed |
| `showmanager_weather.json` | `weather_ble.py` | `show_scheduler.py` (`_weather_loop`), `ajax.php` (Weather tab, Status/kiosk summary, feed, diagnostics) | Latest merged station reading, with `ts` |
| `showmanager_weather_state.json` | `show_scheduler.py` (`_weather_loop`) | `ajax.php` (Weather tab, Status hold banner, feed `paused`/`weather`) | Rule evaluation: active rules and the effect (skip/stop/brightness/effects) |
| `showmanager_locks_state.json` | `show_scheduler.py` (`_locks_loop`) | `show_scheduler.py` (on restart), `ajax.php` (Fixtures tab, Status row) | Which fixture locks are applied, with their OFF commands |
| `showmanager_bg_status.json` | `show_scheduler.py` (`_apply_background`) | `ajax.php` (`get_status`) | Live background music/effect status for the Status tab |
| `xr18_current_fader` | `xr18_bridge.py`, `ajax.php` (`set_music_level`) | `show_scheduler.py`, `ajax.php` (`get_status`) | Current music fader level |
| `xr18_pause_sync` | `show_scheduler.py` (during announcements) | `xr18_bridge.py` | Pauses the bridge's fader sync while music is ducked; the scheduler's watchdog removes it if stale (>5 min) |
| `showmanager_cloud_backup_day` | `show_scheduler.py` | `show_scheduler.py` | Date of the last nightly Dropbox backup (once a day) |
| `showmanager_scheduler.lock` | `show_scheduler.py` | `show_scheduler.py` | Single-instance lock (flock) |
| `showmanager_bridge.lock` | `xr18_bridge.py` | `xr18_bridge.py` | Single-instance lock (flock) |
| `showmanager_weather.lock` | `weather_ble.py` | `weather_ble.py` | Single-instance lock (flock) |

The two weather files are replaced atomically (written to a temp file, then
renamed), so a reader never sees half a reading. The others are small plain
writes. Readers treat a missing, unreadable or stale file as "no data": for
example, a weather reading older than the offline limit releases every weather
hold.

---

## OSC & API reference

| Direction | Protocol | Port | Purpose |
|---|---|---|---|
| FPP → XR18 | UDP | 10024 | Fader commands, `/xremote` heartbeat |
| XR18 → FPP | UDP | 10023 | Fader update notifications |

FPP HTTP API endpoints the plugin uses:

- `GET /api/fppd/status` — playback state, current playlist/sequence, volume
- `GET /api/command/Start%20Playlist/{name}/{repeat}` — start a playlist
- `GET /api/command/Stop%20Now` — stop playback
- `GET /api/command/Effect%20Start/{name}/{ch}/{loop}/{bg}` — start an `.eseq` overlay
- `GET /api/command/FSEQ%20Effect%20Start/{name}/{loop}/{bg}` — overlay an `.fseq`
- `GET /api/command/Effect%20Stop/{name}` · `.../FSEQ%20Effect%20Stop/{name}` — stop an overlay
- `GET /api/plugin-apis/Brightness/{0-200}` — set global brightness (fpp-brightness)
- `GET /api/system/volume` · `PUT /api/system/volume` — read/set FPP volume
