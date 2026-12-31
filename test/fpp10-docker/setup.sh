#!/usr/bin/env bash
# Turns a running official FPP container into a Show Manager test box.
# Run it INSIDE the container (see README.md). Safe to re-run: it updates
# Show Manager to the latest version and restarts its daemons.
set -uo pipefail
PLUGINS=/home/fpp/media/plugins
SM=$PLUGINS/fpp-ShowManager
BR=$PLUGINS/fpp-brightness
mkdir -p "$PLUGINS" /home/fpp/media/logs
chown fpp:fpp "$PLUGINS" /home/fpp/media/logs

get() {  # get <url> <dir>: clone, or update if it's already there
  if [ -d "$2/.git" ]; then sudo -u fpp git -C "$2" pull -q --ff-only
  else sudo -u fpp git clone -q "$1" "$2"; fi || echo "(download/update of $1 FAILED)"
}
echo "=== Plugins ==="
get https://github.com/burnt-past/fpp-ShowManager.git "$SM"
get https://github.com/FalconChristmas/fpp-brightness.git "$BR"

echo "=== Weather reader's Bluetooth library ==="
python3 -c 'import bleak' 2>/dev/null || {
  timeout 180 apt-get update -qq && DEBIAN_FRONTEND=noninteractive timeout 300 apt-get install -yqq python3-bleak >/dev/null
} || echo "(python3-bleak install FAILED)"

echo "=== Building fpp-brightness (about a minute) ==="
if [ -f "$BR/scripts/fpp_install.sh" ]; then
  # FPP's Plugin Manager normally supplies SRCDIR.
  SRCDIR=/opt/fpp/src bash "$BR/scripts/fpp_install.sh" >/tmp/brightness-build.log 2>&1 || tail -15 /tmp/brightness-build.log
  chown -R fpp:fpp "$BR"
fi

echo "=== Restarting fppd and Show Manager ==="
/opt/fpp/scripts/fppd_restart >/dev/null 2>&1 || true
sudo -u fpp setsid bash "$SM/scripts/restart_daemons.sh" >/dev/null 2>&1 </dev/null || true
sleep 8

echo "=== Status ==="
check() { if (set +o pipefail; eval "$2") >/dev/null 2>&1; then echo "  OK    $1"; else echo "  FAIL  $1"; fi; }
P="http://localhost/plugin.php?plugin=fpp-ShowManager&nopage=1"
check "FPP web pages load"         "curl -fsSL -m 20 http://localhost/index.php"
check "FPP API answers"            "curl -fsS -m 10 http://localhost/api/fppd/status"
check "Show Manager page loads"    "curl -fsS -m 20 '$P&page=app.php' | grep -q sm-tabs"
check "Show Manager actions work"  "curl -fsS -m 20 '$P&page=ajax.php&action=get_locks' | grep -q config"
check "fpp-brightness built"       "test -f $BR/libfpp-brightness.so"
check "show_scheduler.py running"  "pgrep -f '[s]how_scheduler.py'"
check "xr18_bridge.py running"     "pgrep -f '[x]r18_bridge.py'"
check "weather_ble.py running"     "pgrep -f '[w]eather_ble.py'"
echo "  Clock: $(date)"
echo "Done. Open http://localhost:8080/"
