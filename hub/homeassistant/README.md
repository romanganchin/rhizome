# Home Assistant: dashboard and alerts

Home Assistant runs on the Pi as a Docker container ("Home Assistant
Container"). It subscribes to Mosquitto, keeps the history of every reading,
draws the dashboard and sends alerts to the phone.

> **Docker in one paragraph:** a *container* bundles a program with all of its
> libraries, so it runs the same everywhere and can't clash with packages
> installed on the Pi. An *image* is the downloadable template; a container is
> a running copy of it. `docker compose` reads [`docker-compose.yml`](docker-compose.yml)
> so the whole setup is one file instead of a long `docker run` command.

This install type has no add-on store, which is fine: Mosquitto already runs
natively on the Pi, and ESPHome runs on the Mac.

## 1. Install Docker on the Pi

```bash
curl -fsSL https://get.docker.com -o get-docker.sh
less get-docker.sh                 # skim it before running a script from the internet
sudo sh get-docker.sh
sudo usermod -aG docker rhizome    # let the rhizome user run docker without sudo
```

Log out and back in (`exit`, then SSH again) so the new group membership takes
effect, then check:

```bash
docker run --rm hello-world
docker compose version
```

## 2. First start

From a checkout of this repo on the Pi:

```bash
cd ~/rhizome/hub/homeassistant
docker compose config      # validate the file
docker compose up -d       # -d = run in the background
docker compose logs -f     # watch it boot (Ctrl-C stops watching, not the container)
```

The first start downloads about 1.5 GB and takes a few minutes. Home
Assistant creates its files under `./config/`, which is gitignored because it
holds the database and login tokens.

Then open **http://rhizome-hub.local:8123** (or `http://10.0.1.168:8123`) on
the Mac and create the owner account.

`restart: unless-stopped` means Docker starts it again after a crash or a
reboot, unless you stopped it yourself with `docker compose stop`.

## 3. Connect to Mosquitto

1. Settings → Devices & services → **Add integration** → **MQTT**.
2. Broker: `localhost` (the container shares the Pi's network, so the broker
   is local), port `1883`.
3. Username `rhizome` and the MQTT password.

MQTT *discovery* is on by default. When a Rhizome publisher connects, it
sends a retained config message to `homeassistant/sensor/<plant_id>_moisture/config`,
and the plant appears as a device without any YAML.

To check the connection: Settings → Devices & services → MQTT → **Configure**
→ "Listen to a topic" → `rhizome/#`.

## 4. Alerts (Phase 1, later)

Install the Home Assistant Companion app on the phone and log in. A simple
alert is an automation: *when* `sensor.<plant>_moisture` is below 25 for 1
hour, *then* send a notification to the phone.

## Updating

```bash
docker compose pull && docker compose up -d
docker image prune -f      # delete the old image
```
