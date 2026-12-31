#!/usr/bin/env bash
# Provision a Debian 13 VM into an FPP 10 box with fpp-ShowManager installed.
# Idempotent: the slow FPP compile only runs once.
set -euo pipefail

FPP_BRANCH="${FPP_BRANCH:-v10.6}"   # 10.6+ has the time-zone fix
PLUGIN_URL="https://github.com/burnt-past/fpp-ShowManager.git"
PLUGIN_BRANCH="${PLUGIN_BRANCH:-main}"
PLUGIN_DIR="/home/fpp/media/plugins/fpp-ShowManager"
log() { echo -e "\n=== $* ===\n"; }

# --- 0. Pre-answer GRUB's install-disk question -------------------------------
# Vagrant base boxes remember the disk GRUB was installed to when the box was
# built; in your VM that disk has a different ID, so any grub-pc upgrade (FPP's
# installer upgrades packages) stops to ask which disk to use, and fails when
# nobody can answer. Point it at this VM's boot disk, then finish any package
# setup a previous failed run left half-done.
export DEBIAN_FRONTEND=noninteractive
ROOTDISK="/dev/$(lsblk -ndo NAME,TYPE | awk '$2=="disk" && $1 !~ /^(zram|loop|ram)/{print $1; exit}')"   # the VM's (only) disk
if [ -b "$ROOTDISK" ]; then
  echo "grub-pc grub-pc/install_devices multiselect $ROOTDISK" | debconf-set-selections
fi
dpkg --configure -a || true

# --- 1. FPP 10 (only if not already installed) -------------------------------
# "Installed" means the compile produced fppd AND the installer reached its last
# step (writing the Apache content policy). Judge by those results, not by the
# installer's exit code: on a desktop install it ends by copying a log that only
# exists when it was started from /root, so it can exit non-zero after a
# complete install. A run that really failed part-way is retried from scratch.
fpp_installed() {
  [ -x /opt/fpp/src/fppd ] && [ -f /home/fpp/media/config/csp_allowed_domains.json ]
}
if fpp_installed; then
  log "FPP already installed at /opt/fpp — skipping compile"
else
  log "Installing FPP ${FPP_BRANCH} — this compiles fppd and can take 10-40 min"
  rm -rf /opt/fpp /home/fpp/media/config/csp_allowed_domains.json
  apt-get update -qq
  apt-get install -yq git ca-certificates
  git clone --depth 1 --branch "${FPP_BRANCH}" https://github.com/FalconChristmas/fpp /opt/fpp
  touch /root/FPP_Install.log      # the log its final step expects to copy
  # Desktop mode (auto-detected on a generic VM) skips host network reconfig.
  # (`yes` dies of SIGPIPE when the installer finishes, hence the || true.)
  yes | bash /opt/fpp/SD/FPP_Install.sh --branch "${FPP_BRANCH}" || true
  if ! fpp_installed; then
    log "FPP install did NOT complete — see the errors above"
    exit 1
  fi
fi

# --- 2. Make sure the fpp user + media tree exist ----------------------------
id fpp >/dev/null 2>&1 || useradd -m -d /home/fpp fpp
mkdir -p /home/fpp/media/plugins /home/fpp/media/config /home/fpp/media/logs

# --- 3. Install the plugin from GitHub, the way a real player does -----------
# Its own clone, NOT a link to the shared folder on your PC: FPP runs git in
# each plugin's folder (update checks, and Update can reset/clean it), which is
# very slow over a VirtualBox share and could discard files in your checkout.
[ -L "$PLUGIN_DIR" ] && rm "$PLUGIN_DIR"             # link made by older versions of this script
chown fpp:fpp /home/fpp/media/plugins
if [ ! -d "$PLUGIN_DIR/.git" ]; then
  log "Installing Show Manager from ${PLUGIN_URL}"
  sudo -u fpp git clone --branch "$PLUGIN_BRANCH" "$PLUGIN_URL" "$PLUGIN_DIR"
else
  log "Updating Show Manager"
  sudo -u fpp git -C "$PLUGIN_DIR" pull --ff-only || echo "(plugin update FAILED — keeping the installed version)"
fi

# --- 4. Announcement playback, weather reader + brightness-fade plugin --------
apt-get install -yq ffmpeg mpg123 || true
# Bluetooth library for weather_ble.py. The VM has no Bluetooth radio, so the
# reader just idles here, but it should start.
apt-get install -yq python3-bleak || echo "(python3-bleak install FAILED — weather reader won't start)"
if [ ! -d /home/fpp/media/plugins/fpp-brightness ]; then
  git clone --depth 1 https://github.com/FalconChristmas/fpp-brightness \
    /home/fpp/media/plugins/fpp-brightness || echo "(fpp-brightness clone skipped)"
fi
# It's a compiled plugin: cloning alone does nothing until it's built.
if [ -d /home/fpp/media/plugins/fpp-brightness ]; then
  SRCDIR=/opt/fpp/src bash /home/fpp/media/plugins/fpp-brightness/scripts/fpp_install.sh \
    || echo "(fpp-brightness build FAILED — brightness fades won't work in this VM)"
fi
chown -R fpp:fpp /home/fpp/media/plugins

# --- 5. Bring services up -----------------------------------------------------
log "Starting FPP services"
# FPP's web UI only answers the box itself until this file opens it up. FPP
# writes it at boot (src/boot/FPPINIT_Config.cpp setupApache), so straight after
# an install every page is "403 Forbidden" from your PC. Same content as FPP's;
# an existing file (e.g. you set a UI password) is left alone.
UICONF=/home/fpp/media/config/ui-password-config.conf
if [ ! -s "$UICONF" ]; then
  printf '<RequireAny>\n  Require all granted\n</RequireAny>\n\nSetEnvIf Host ^ LOCAL_PROTECT=0\n' > "$UICONF"
  chown fpp:fpp "$UICONF"
fi
# The installer reconfigures PHP to run as the fpp user, but PHP is already
# running with its old settings; until it restarts, every page is a 503.
for u in /lib/systemd/system/php*-fpm.service; do
  systemctl restart "$(basename "$u")" || true
done
systemctl enable apache2 2>/dev/null || true
systemctl restart apache2 || true
systemctl enable fppd 2>/dev/null || true
systemctl restart fppd || true       # restart so it loads fpp-brightness
# Start our daemons now; on subsequent boots FPP's postStart hook launches them.
# Detached with output closed, so they don't hold this provisioning session open.
sudo -u fpp mkdir -p /home/fpp/media/logs 2>/dev/null || true
chown fpp:fpp /home/fpp/media/logs /home/fpp/media/config
sudo -u fpp setsid bash "$PLUGIN_DIR/scripts/restart_daemons.sh" >/dev/null 2>&1 </dev/null || true
sleep 8

# --- 6. Say what is actually running -----------------------------------------
log "Status"
check() { if (set +o pipefail; eval "$2") >/dev/null 2>&1; then echo "  OK    $1"; else echo "  FAIL  $1"; fi; }
check "Apache web server"            "systemctl is-active apache2"
check "fppd (the FPP player)"        "pgrep -x fppd"
check "Web UI opens from your PC"    "grep -qE 'all granted|valid-user' $UICONF"
PLUG="http://localhost/plugin.php?plugin=fpp-ShowManager&nopage=1"
check "FPP web pages load (PHP)"     "curl -fsSL -m 20 http://localhost/index.php"
check "Show Manager page loads"      "curl -fsS -m 20 '$PLUG&page=app.php' | grep -q sm-tabs"
check "Show Manager actions work"    "curl -fsS -m 20 '$PLUG&page=ajax.php&action=get_locks' | grep -q config"
check "FPP API answers"              "curl -fsS -m 10 http://localhost/api/fppd/status"
check "fpp-brightness built"         "ls /home/fpp/media/plugins/fpp-brightness/libfpp-brightness.so"
check "Show Manager installed"       "test -f $PLUGIN_DIR/ajax.php"
check "show_scheduler.py running"    "pgrep -f '[s]how_scheduler.py'"
check "xr18_bridge.py running"       "pgrep -f '[x]r18_bridge.py'"
check "weather_ble.py running"       "pgrep -f '[w]eather_ble.py'"

log "Done. Open http://localhost:8080/  (Status/Control -> Plugins -> Show Manager)"
echo "Any FAIL above: run  vagrant reload  once, then check again with  vagrant provision"
