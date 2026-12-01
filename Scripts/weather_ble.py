#!/usr/bin/env python3
"""
Shelly BLU WS90 (BTHome v2) weather reader for Show Manager.

Continuously scans BLE, decodes the weather station's BTHome v2 advertisements
(the WS90 alternates two payloads — wind/light/UV in one, temp/humidity/rain in
the other), merges them into one current reading, and writes it to
/tmp/showmanager_weather.json for the scheduler and the UI to read.

Local-only (no cloud, no gateway). Fail-safe: if Bluetooth or the station is
unavailable it simply stops updating the file; consumers treat a stale/missing
reading as "unknown" and never act on it. Single-instance via flock.

Config: /home/fpp/media/config/ShowManagerWeather.config
  { "mac": "AA:BB:CC:DD:EE:FF" }      # the station's BLE address (required)

Also supports a one-shot scan for setup:  weather_ble.py --scan  -> JSON of
nearby BTHome devices (name + mac), so the UI can offer a pick-list.
"""
import asyncio
import fcntl
from collections import deque
import json
import logging
import logging.handlers
import os
import sys
import time

WEATHER_CONFIG = "/home/fpp/media/config/ShowManagerWeather.config"
STATE_FILE     = "/tmp/showmanager_weather.json"
LOCK_PATH      = "/tmp/showmanager_weather.lock"
LOG_PATH       = "/home/fpp/media/logs/showmanager.log"
FCD2           = "0000fcd2-0000-1000-8000-00805f9b34fb"   # BTHome service-data UUID

# BTHome v2 object table: id -> (name, length, factor, signed). Full table so the
# parser never desyncs on an object we don't surface.
M = {
 0x00:("packet_id",1,1,0),0x01:("battery_pct",1,1,0),0x02:("temperature_c",2,0.01,1),
 0x03:("humidity_pct",2,0.01,0),0x04:("pressure_mbar",3,0.01,0),0x05:("illuminance_lux",3,0.01,0),
 0x06:("mass_kg",2,0.01,0),0x07:("mass_lb",2,0.01,0),0x08:("dewpoint_c",2,0.01,1),
 0x09:("count",1,1,0),0x0A:("energy_kwh",3,0.001,0),0x0B:("power_w",3,0.01,0),
 0x0C:("voltage_v",2,0.001,0),0x0D:("pm25",2,1,0),0x0E:("pm10",2,1,0),0x0F:("bin_generic",1,1,0),
 0x10:("bin_power",1,1,0),0x11:("bin_opening",1,1,0),0x12:("co2",2,1,0),0x13:("voc",2,1,0),
 0x14:("moisture_pct",2,0.01,0),0x15:("bin_battery",1,1,0),0x16:("bin_batt_charging",1,1,0),
 0x17:("bin_co",1,1,0),0x18:("bin_cold",1,1,0),0x19:("bin_connectivity",1,1,0),0x1A:("bin_door",1,1,0),
 0x1B:("bin_garage",1,1,0),0x1C:("bin_gas",1,1,0),0x1D:("bin_heat",1,1,0),0x1E:("bin_light",1,1,0),
 0x1F:("bin_lock",1,1,0),0x20:("rain_wet",1,1,0),0x21:("bin_motion",1,1,0),0x22:("bin_moving",1,1,0),
 0x23:("bin_occupancy",1,1,0),0x24:("bin_plug",1,1,0),0x25:("bin_presence",1,1,0),
 0x26:("bin_problem",1,1,0),0x27:("bin_running",1,1,0),0x28:("bin_safety",1,1,0),
 0x29:("bin_smoke",1,1,0),0x2A:("bin_sound",1,1,0),0x2B:("bin_tamper",1,1,0),
 0x2C:("bin_vibration",1,1,0),0x2D:("bin_window",1,1,0),0x2E:("humidity_pct",1,1,0),
 0x2F:("moisture_pct",1,1,0),0x3A:("button",1,1,0),0x3B:("dimmer",1,1,0),0x3C:("obj3c",2,1,0),
 0x3D:("count16",2,1,0),0x3E:("count32",4,1,0),0x3F:("rotation_deg",2,0.1,1),
 0x40:("distance_mm",2,1,0),0x41:("distance_m",2,0.1,0),0x42:("duration_s",3,0.001,0),
 0x43:("current_a",2,0.001,0),0x44:("wind_speed_ms",2,0.01,0),0x45:("temperature_c",2,0.1,1),
 0x46:("uv_index",1,0.1,0),0x47:("volume_l",2,0.1,0),0x48:("volume_ml",2,1,0),
 0x49:("vol_flow",2,0.001,0),0x4A:("voltage_v",2,0.1,0),0x4B:("gas_m3",3,0.001,0),
 0x4C:("gas_m3",4,0.001,0),0x4D:("energy_kwh",4,0.001,0),0x4E:("volume_l",4,0.001,0),
 0x4F:("water_l",4,0.001,0),0x50:("timestamp",4,1,0),0x51:("accel",2,0.001,0),
 0x52:("gyro",2,0.001,0),0x53:("text",1,1,0),0x54:("raw",1,1,0),0x55:("vol_storage",4,0.001,0),
 0x56:("conductivity",2,1,0),0x57:("temp_c1",1,1,1),0x58:("temp_c035",1,0.35,1),
 0x59:("count_s8",1,1,1),0x5A:("count_s16",2,1,1),0x5B:("count_s32",4,1,1),0x5C:("power_w",4,0.01,1),
 0x5D:("current_a",2,0.001,1),0x5E:("wind_dir_deg",2,0.01,0),0x5F:("rain_mm",2,0.1,0),
 0x60:("channel",1,1,0),0x61:("rpm",2,1,0),0x62:("speed_ms",4,0.000001,1),
 0x63:("accel",4,0.000001,1),0x64:("light_level",1,1,0),0x65:("settings_rev",1,1,0),
 0x66:("frequency_hz",2,0.01,0),0x67:("progress_pct",2,1,0),
}

_handler = logging.handlers.RotatingFileHandler(LOG_PATH, maxBytes=2_000_000, backupCount=3)
_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s [weather] %(message)s"))
logging.basicConfig(level=logging.INFO, handlers=[_handler])
log = logging.getLogger(__name__)


def load_cfg():
    try:
        with open(WEATHER_CONFIG) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except FileNotFoundError:
        return {}
    except Exception as e:
        log.warning("Config read error: %s", e)
        return {}


def decode(data: bytes) -> dict:
    """Decode a BTHome v2 service-data payload into named readings."""
    out = {}
    if not data:
        return out
    info = data[0]
    if info & 0x01:                       # encrypted — we have no bindkey
        return {"_encrypted": True}
    i, seen = 1, {}
    while i < len(data):
        oid = data[i]; i += 1
        if oid not in M:
            out["_unknown_obj"] = hex(oid); break    # unknown length -> stop safely
        name, length, factor, signed = M[oid]
        raw = data[i:i + length]; i += length
        if len(raw) < length:
            break
        val = int.from_bytes(raw, "little", signed=bool(signed))
        val = round(val * factor, 3) if factor != 1 else val
        if name in out:                   # duplicate id (e.g. two 0x44: speed then gust)
            if oid == 0x44 and "wind_gust_ms" not in out:
                name = "wind_gust_ms"
            else:
                seen[name] = seen.get(name, 1) + 1
                name = f"{name}_{seen[name]}"
        out[name] = val
    return out


def _derive(r: dict) -> dict:
    """Add convenience fields the UI/rules use (mph, °F)."""
    if "wind_speed_ms" in r: r["wind_mph"]  = round(r["wind_speed_ms"] * 2.23694, 1)
    if "wind_gust_ms"  in r: r["gust_mph"]  = round(r["wind_gust_ms"]  * 2.23694, 1)
    if "temperature_c" in r: r["temp_f"]    = round(r["temperature_c"] * 9/5 + 32, 1)
    return r


RAIN_WINDOW_S = 20 * 60     # look-back for the rain-rate estimate
RAIN_MIN_SPAN = 5 * 60      # need at least this much history before reporting


def rain_rate(hist: deque, now: float, mm: float):
    """Track the station's cumulative rain counter and return mm/h over the
    recent window (None until there's enough history). A counter that goes
    DOWN (daily/event reset) restarts the history."""
    if hist and mm < hist[-1][1]:
        hist.clear()
    hist.append((now, mm))
    while hist and now - hist[0][0] > RAIN_WINDOW_S:
        hist.popleft()
    span = now - hist[0][0]
    if span < RAIN_MIN_SPAN:
        return None
    return round((mm - hist[0][1]) / (span / 3600.0), 2)


def write_state(readings: dict):
    doc = dict(readings)
    doc["ts"] = time.time()
    tmp = STATE_FILE + ".tmp"
    try:
        with open(tmp, "w") as f:
            json.dump(doc, f)
        os.replace(tmp, STATE_FILE)
    except Exception as e:
        log.warning("State write error: %s", e)


async def scan_once(seconds=8):
    """One-shot discovery: print JSON of nearby BTHome devices (for setup)."""
    from bleak import BleakScanner
    found = {}
    def cb(dev, adv):
        if FCD2 in (adv.service_data or {}):
            found[dev.address.upper()] = {"mac": dev.address.upper(),
                                          "name": adv.local_name or "",
                                          "rssi": adv.rssi}
    s = BleakScanner(detection_callback=cb)
    await s.start(); await asyncio.sleep(seconds); await s.stop()
    print(json.dumps({"devices": sorted(found.values(), key=lambda d: d["rssi"], reverse=True)}))


async def run():
    from bleak import BleakScanner
    log.info("Weather BLE reader starting")
    merged = {}
    rain_hist = deque()
    cur_mac = None
    while True:
        cfg = load_cfg()
        mac = (cfg.get("mac") or "").upper()
        if not mac:
            # No station configured yet — idle and re-check.
            await asyncio.sleep(15)
            continue
        cur_mac = mac

        def cb(dev, adv):
            if dev.address.upper() != cur_mac:
                return
            sd = (adv.service_data or {}).get(FCD2)
            if not sd:
                return
            d = decode(bytes(sd))
            if d.get("_encrypted"):
                return
            for k, v in d.items():
                if k.startswith("_") or k == "packet_id":
                    continue
                merged[k] = v
            if "rain_mm" in d:
                r = rain_rate(rain_hist, time.time(), d["rain_mm"])
                if r is not None:
                    merged["rain_rate_mmh"] = r
            merged["mac"] = dev.address.upper()
            merged["rssi"] = adv.rssi
            write_state(_derive(dict(merged)))

        scanner = BleakScanner(detection_callback=cb)
        try:
            await scanner.start()
            log.info("Scanning for station %s", mac)
            # Keep scanning; drop out if the configured MAC changes.
            while (load_cfg().get("mac") or "").upper() == mac:
                await asyncio.sleep(10)
            log.info("Station MAC changed — restarting scan")
        except Exception as e:
            log.warning("BLE scan error (retrying in 15s): %s", e)
            await asyncio.sleep(15)
        finally:
            try:
                await scanner.stop()
            except Exception:
                pass


def main():
    try:
        import bleak  # noqa: F401
    except ImportError:
        msg = "python3-bleak is not installed — run: sudo apt install -y python3-bleak"
        if "--scan" in sys.argv:
            print(json.dumps({"error": msg, "devices": []}))
        else:
            log.error("Weather reader not started: %s", msg)
        return
    if "--scan" in sys.argv:
        asyncio.run(scan_once())
        return
    # Single-instance lock.
    try:
        fd = os.open(LOCK_PATH, os.O_RDWR | os.O_CREAT, 0o666)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        log.warning("Another weather reader is already running — exiting this copy")
        return
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
