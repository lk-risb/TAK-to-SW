# TAK-to-SW

Joins TAK Server and SitaWare HQ. One program, both ways, on Linux, Windows or macOS.

Lithuanian: [README-LT.md](README-LT.md)

| In TAK | In SitaWare |
|---|---|
| marker, drawing | object of an NVG feed (SitaWare fetches it) |
| TAK user | force track, over NFFI or FFI |
| marker, drawing | object of a layer that SitaWare exports as NVG |

Nothing goes back to the system it came from. What its own system deletes disappears on the other side too. The bridge must be running at that moment:
a TAK marker deleted while it is off stays in SitaWare for up to a day, and a SitaWare object deleted while it is off stays in TAK until a TAK user deletes it.

The translation is done by [transformer](https://github.com/lk-risb/transformer), a git submodule. Tested with a real TAK Server and SitaWare HQ: a marker reached the NVG feed, and a TAK user reached SitaWare as a friendly unit (FFI). Not tested there: SitaWare reading the NVG feed, NFFI, and SitaWare to TAK.

## Install

Needs git and Python 3.11 or newer. In Windows write `py` instead of `python3`.

```sh
git clone https://github.com/lk-risb/TAK-to-SW.git
cd TAK-to-SW
python3 tak_to_sw.py install
```

Update: `git pull`, then the last command again.

## Settings

1. Copy `settings.env.example` to `settings.env`.
2. TAK Server: make a client certificate for this program. A `.p12` file becomes the files that it needs with:

   ```sh
   mkdir certs
   openssl pkcs12 -legacy -in client.p12 -clcerts -nokeys -out certs/client.pem
   openssl pkcs12 -legacy -in client.p12 -nocerts -nodes -out certs/client.key
   openssl pkcs12 -legacy -in truststore.p12 -nokeys -out certs/ca.pem
   ```

3. SitaWare, markers and drawings: add an NVG Import Subscription with the address `https://<this machine>:8088/nvg` and the user and password of the settings.
4. SitaWare, TAK users: add an IP1 Client in the NFFI and FFI manager. Its port goes into `SITAWARE_FORCE_CONNECT`.
5. SitaWare to TAK: export the layers that TAK users must see as NVG 2.0. Put the address of the export into a file that only this program's user can read.
   Do not export the layer with the force tracks: every TAK user would come back to TAK as a second marker.

Without step 4 or 5 that part is off. NFFI and FFI have no login and no encryption: use a VPN.

## Run

```sh
.venv/bin/python tak_to_sw.py
```

In Windows: `.venv\Scripts\python tak_to_sw.py`.

As a service on Linux, as root, with the checkout and its settings in `/opt/TAK-to-SW`:

```sh
cd /opt/TAK-to-SW
useradd --system --home-dir /opt/TAK-to-SW --shell /usr/sbin/nologin tak-to-sw
install -d -o tak-to-sw -g tak-to-sw -m 700 state
chgrp -R tak-to-sw settings.env certs
chmod -R u=rwX,g=rX,o= settings.env certs
cp tak-to-sw.service /etc/systemd/system/
systemctl enable --now tak-to-sw
```

`curl -u <user> http://127.0.0.1:8088/healthz` shows how many objects the feed holds and when SitaWare last fetched it.

## Test

```sh
.venv/bin/python -m pip install pytest
.venv/bin/python -m pytest tests
```

License: [EUPL-1.2](LICENSE)
