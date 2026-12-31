# FPP 10 test box in Docker

The quickest way to try Show Manager on FPP 10: FPP's official 10.6 image, no
compiling. Use this instead of `../fpp10-vm` on Windows PCs where VirtualBox
freezes because Windows' own hypervisor (WSL 2, Docker, Memory Integrity) is on.

Needs [Docker Desktop](https://www.docker.com/products/docker-desktop/), running.

```powershell
cd test/fpp10-docker
docker run -d --name fpp10 -p 8080:80 --tmpfs /run/apache2 -v fpp10-media:/home/fpp/media falconchristmas/fpp:10.6
docker cp setup.sh fpp10:/tmp/setup.sh
docker exec fpp10 bash /tmp/setup.sh
docker exec fpp10 curl -s -X PUT -d "America/Los_Angeles" http://localhost/api/settings/TimeZone
```

`--tmpfs /run/apache2` matters: without it, a restart can leave Apache's old PID
file behind, and the container exits with `httpd (pid …) already running`. The
last command sets the time zone in FPP's settings; changing it any other way is
undone at the next start.

Then open <http://localhost:8080/> → **Status/Control → Plugins → Show Manager**.
The checklist is in [../fpp10-vm/README.md](../fpp10-vm/README.md).

| | |
|---|---|
| Update Show Manager to the latest `main` | `docker exec fpp10 bash /tmp/setup.sh` |
| Stop / start / reboot | `docker stop fpp10` / `docker start fpp10` / `docker restart fpp10` (FPP's own Reboot button can't work in a container) |
| See the plugin log | `docker exec fpp10 tail -n 40 /home/fpp/media/logs/showmanager.log` |
| Test the website feed (answers only from inside) | `docker exec fpp10 curl -s "http://localhost:8088/?key=YOURKEY"` |
| Delete everything | `docker rm -f fpp10` then `docker volume rm fpp10-media` |

Settings, playlists and uploads live in the `fpp10-media` volume and survive
stop/start. Set `:v9.5` instead of `:10.6` (with another name, volume and port)
to compare with FPP 9.5.

**Can't be tested here:** real audio output, the XR18 mixer, Bluetooth (the
weather station) and FPP's boot process. Those need real hardware.
