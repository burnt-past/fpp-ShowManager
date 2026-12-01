# Fixture locks

The **Fixtures** tab holds fixtures on at set times — floods on at sunset, a
stage par on for an event — and replaces the command entries you'd otherwise
add to FPP's own scheduler.

## Why not FPP's scheduler

FPP's scheduler fires a command **once**, at its start time. If fppd restarts
(or the box reboots) during the evening, overlay models are cleared and the
fixture stays dark until tomorrow. You also need a second entry to turn it off.

A Show Manager lock is **state‑based**: every 15 seconds the scheduler checks
each lock's window and holds it there.

- **On** when the window opens; **off** when it closes, from one entry.
- **Re‑applied** after an fppd restart, a reboot, or a plugin restart mid‑window.
- **Edited while on**: the new color or command is applied right away.
- **Deleted while on**: its off command runs.

## Setting up a lock

| Field | |
|---|---|
| **Days** | Weekdays the window *starts* on. A window that runs past midnight belongs to the day it started. |
| **Dates** | Optional date range (blank = every week). |
| **On at / Off at** | A clock time, or **Sunset / Sunrise / Dusk / Dawn** with a ± minute offset. Sun times use the Latitude/Longitude in FPP's settings. An off time at or before the on time runs past midnight; equal times = all day. |
| **Action** | **Model: solid color**: pick Pixel Overlay models, a color, and the layer (Opaque overrides the show on those models; Transparent blends). Off disables the overlay so the models go back to the sequence. **Any FPP command**: pick an On command and an optional Off command, with arguments labelled from FPP's own command list (DMX, GPIO, plugin commands, …). |
| **Release while a show runs** | Off while a show plays, back on after. Leave unticked for fixtures the show doesn't use. |
| **Re‑apply every minute** | Re‑runs the On command each minute while active, for something else that might clear it. |

**Test on / Test off** run the command immediately so you can check the
fixture. A test stays in effect until you test off, or until the scheduler
changes that lock's state.

Locks follow **Disable system** (all off) and keep running through blackouts,
like the background effect. The Status page shows which locks are on.

## Moving over from FPP's scheduler

1. **Fixtures → Import from FPP scheduler** lists the command entries in FPP's
   schedule. Matching on/off pairs for the same model (a *Overlay Model Fill*
   and a later *Overlay Model State → Disabled* / *Overlay Model Clear* on the
   same days) become one lock. Other commands come across as **Any FPP command**
   locks.
2. Check each lock, then **Save fixtures**.
3. In FPP's **Scheduler**, disable (untick) the imported entries so they don't
   run twice. Show Manager never edits FPP's schedule.

## Files

| File | Purpose |
|---|---|
| `ShowManagerLocks.config` | The locks (included in backups) |
| `/tmp/showmanager_locks_state.json` | Which locks are applied right now (UI, and turning off a lock whose window ended while the scheduler was down) |
