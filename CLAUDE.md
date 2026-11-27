# Rhizome: session brief for Phase 1 repo setup

Paste this into a new session, or save it as `CLAUDE.md` in the repo root.

## Project in one paragraph

Rhizome is an autonomous plant-care robot built in stages. **Phase 1 (this session's scope) is sensing.** Soil moisture readings travel from plant pots to a Raspberry Pi hub over MQTT, and Home Assistant shows them and sends alerts. Later phases add a ROS2 mobile robot (C++) that reads the same MQTT topics through a bridge node, then a watering module and an arm. The repo also hosts the project blog on GitHub Pages. The goal is a portfolio piece for C++/ROS2/systems interviews by March 2027, so code should be clean, small and well-commented, and the README should read well.

## Current state (Nov 19, 2026)

**Hub: Raspberry Pi 5 (4GB)**, in the official case with a fan
- Raspberry Pi OS Lite (64-bit), fully updated
- Hostname `rhizome-hub`, user `rhizome`, key-only SSH from the Mac (`ssh rhizome@rhizome-hub.local`)
- Static IP via DHCP reservation: `10.0.1.168`, on an Apple AirPort network (`10.0.1.0/24`, gateway `10.0.1.1`)
- **Mosquitto is installed and working (Nov 21):** `/etc/mosquitto/conf.d/rhizome.conf` contains `listener 1883`, `allow_anonymous false` and `password_file /etc/mosquitto/passwd`; MQTT user `rhizome`; tested from the Pi itself and from the Mac (`10.0.1.168`)
- Not installed yet: Docker, Home Assistant, SPI

**Parts on hand**
- 3x ELEGOO ESP32 dev boards: classic ESP-WROOM-32, 30-pin, USB-C, CP2102 USB-serial, headers pre-soldered
- 10x AITRIP capacitive soil moisture sensors (v1.2, 3.3–5.5V, with 3-wire cables)
- 2x MCP3008-I/P (DIP, 8-channel, 10-bit ADC over SPI)
- HUAREW breadboard and jumper wire kit
- No USB cables or chargers for the nodes yet (to be bought after measuring outlet distances)

**Dev machine:** Mac. ESPHome is installed there with `pip install esphome`, and nodes are built and flashed from the Mac.

## Architecture (decided, don't revisit)

```
Wired test plant:  sensor → MCP3008 → Pi (Python script) ─┐
                                                           ├─► Mosquitto (Pi, native) ─► Home Assistant (Pi, Docker)
ESPHome nodes:     sensor → ESP32 ──Wi-Fi─────────────────┘                          └─► (later) C++ ROS2 bridge on the robot
```

- **Mosquitto** runs directly on the Pi (apt), port 1883, LAN-accessible, with username/password auth, no anonymous access.
- **Home Assistant Container** runs in Docker on the Pi (`network_mode: host`), port 8123, connected to Mosquitto through the MQTT integration. There's no add-on store, which is fine.
- **ESPHome** runs on the Mac only, for building and flashing. Nodes use MQTT, not the native API.
- **Order of work:** the first plant is wired through the MCP3008 as a test (a Python script on the Pi), then replaced by an ESP32 node **publishing to the same topic**, so its history in Home Assistant continues unbroken.

## MQTT conventions (used by every publisher)

| Topic | Payload | Retained |
|---|---|---|
| `rhizome/plant/<plant_id>/moisture` | Moisture % as a plain number, e.g. `41.5` | no |
| `rhizome/plant/<plant_id>/moisture_raw` | Raw ADC reading as a plain number | no |
| `rhizome/plant/<plant_id>/status` | `online` / `offline` (birth + last will) | yes |
| `homeassistant/sensor/<plant_id>_moisture/config` | Home Assistant MQTT discovery JSON | yes |

- `plant_id` is lowercase with hyphens, e.g. `monstera`, `pothos-kitchen`.
- Publish every 5 minutes by default (configurable).
- ESPHome: set `mqtt.topic_prefix: rhizome/plant/<plant_id>` and explicit `state_topic`s so ESPHome nodes match the table exactly.

## Hardware details

**MCP3008 → Pi 5 (SPI0, CE0); everything at 3.3V, nothing on 5V pins 2/4**

| MCP3008 pin | Connects to |
|---|---|
| 16 VDD, 15 VREF | 3.3V (Pi pin 1) via the + rail |
| 14 AGND, 9 DGND | GND (Pi pin 6) via the − rail |
| 13 CLK | Pi pin 23 (GPIO11 SCLK) |
| 12 DOUT | Pi pin 21 (GPIO9 MISO) |
| 11 DIN | Pi pin 19 (GPIO10 MOSI) |
| 10 CS | Pi pin 24 (GPIO8 CE0) |
| 1 CH0 | Sensor AOUT |

Sensor VCC → + rail (3.3V), GND → − rail.

**ESP32 node (classic ESP32):** sensor VCC → 3V3, GND → GND, AOUT → **GPIO34** (an ADC1 pin; ADC2 doesn't work with Wi-Fi on; GPIO3 is UART RX). Use full-range attenuation (`12db` in current ESPHome; check the docs, since older versions call it `11db`). Board: `esp32dev`.

**Calibration:** each sensor reads differently. Record a "dry" value (in air) and a "wet" value (in water). Higher raw = drier. Percent = linear map of raw between dry → 0% and wet → 100%, clamped to 0–100.

## Working preferences

- Use **vi** in any instructions, not nano.
- Pass secrets through **environment variables**, never typed inline in commands; e.g. `read -s MQTT_PASS && export MQTT_PASS`, then `-P "$MQTT_PASS"`. Scripts read the password from an env var.
- Zed is **blocked from the local network** (macOS Local Network permission) on purpose: the agent writes code on the Mac, and the user runs anything that touches the Pi or the network from Terminal. Don't try to SSH, ping or connect to the Pi or the broker.
- The user is learning: when introducing a Linux or networking concept, explain it briefly.

## Constraints and gotchas

- **No secrets in git.** The Mosquitto password file, ESPHome `secrets.yaml`, any `.env` or real `config.yaml` with credentials are all gitignored. Commit `*.example` versions instead.
- **Pi 5 GPIO:** use `gpiozero` with the `lgpio` backend. `RPi.GPIO` does not work on the Pi 5. Install `python3-gpiozero python3-lgpio` with apt, and create the venv with `--system-site-packages` so it can see lgpio.
- **SPI must be enabled:** `sudo raspi-config nonint do_spi 0`.
- **paho-mqtt 2.x:** construct the client with `mqtt.CallbackAPIVersion.VERSION2`.
- **Mosquitto 2.x** listens on localhost only by default. The config needs `listener 1883`, `allow_anonymous false` and `password_file`.
- Keep files small and readable, with comments that explain *why*. Prefer the standard library plus a few well-known dependencies.

## Target repo layout

```
rhizome/
├── README.md
├── .gitignore
├── hub/
│   ├── mosquitto/        rhizome.conf (→ /etc/mosquitto/conf.d/), README.md
│   ├── homeassistant/    docker-compose.yml, README.md
│   └── wired-plant/      wired_plant.py, calibrate.py, config.example.yaml,
│                         rhizome-wired-plant.service, requirements.txt, README.md
├── nodes/esphome/        plant-node.yaml (template w/ substitutions), secrets.example.yaml, README.md
└── docs/                 GitHub Pages (Jekyll) blog
    ├── _config.yml, index.md, about.md
    ├── _drafts/          part-1-sensing-hub.md
    └── assets/           images/, diagrams/
```

## Tasks for this session

1. **Scaffold** the layout above, plus a `.gitignore` covering secrets, Python venvs and caches, ESPHome's `.esphome/` build folder, and Home Assistant's `config/` runtime files.
2. **`README.md`:** what Rhizome is, the staged roadmap, an architecture diagram (Mermaid), the hardware list, the wiring table, the MQTT conventions, a quick-start linking to each folder's README, and a link to the blog.
3. **`hub/mosquitto/`:** `rhizome.conf` (matching what's already deployed, see "Current state"), plus a README documenting the install, `mosquitto_passwd -c`, the `chown mosquitto:mosquitto` / `chmod 640` on the password file (and why), restart, and test steps using `mosquitto_sub -t 'rhizome/#' -v` and `mosquitto_pub` with `-P "$MQTT_PASS"`. Note the macOS Local Network permission gotcha.
4. **`hub/homeassistant/`:** a `docker-compose.yml` with image `ghcr.io/home-assistant/home-assistant:stable`, `network_mode: host`, `privileged: true`, `TZ=America/New_York`, volumes `./config:/config` and `/run/dbus:/run/dbus:ro`, and `restart: unless-stopped`. The README covers the Docker install on the Pi (`get.docker.com`), first start, and adding the MQTT integration (broker `localhost`).
5. **`hub/wired-plant/`:**
   - `calibrate.py`: prints live raw readings from one channel or all 8 side by side (`--channels 0-7`), refreshing about once a second, to test sensors in bulk and capture dry and wet values.
   - `wired_plant.py`: reads MCP3008 channel N (median of several samples), converts to percent using the config, publishes `moisture` and `moisture_raw`, sends the Home Assistant discovery message and birth/last-will status, reconnects on failure, logs to stdout, and handles `--once` and `--config PATH` flags.
   - `config.example.yaml`: broker host, port, username and password (or the password from an environment variable), plant_id, channel, dry/wet values, and interval.
   - A systemd unit, running as user `rhizome` from the repo's venv with `Restart=always`, plus `requirements.txt` and a README with setup steps.
6. **`nodes/esphome/`:** a `plant-node.yaml` template using `substitutions` (plant_id, friendly name, dry/wet calibration) with Wi-Fi, MQTT (topic_prefix and explicit state topics per the conventions), OTA, logger, an ADC sensor on GPIO34 sampling every 5 minutes with a `calibrate_linear` + `clamp` filter for percent and a separate raw sensor, plus `secrets.example.yaml`. The README covers the first USB flash (`esphome run`, CP210x driver note, BOOT button tip), OTA updates afterwards, and calibration.
7. **`docs/`:** a minimal Jekyll site for GitHub Pages (theme `minima`, `baseurl: /rhizome`), an `index.md` listing posts, and an `about.md`. Add a **draft** of post 1 in `_drafts/` using the outline below. Include a short note in the README on enabling Pages: Settings → Pages → Deploy from branch → `main` → `/docs`.

**Done when:** no secrets are tracked; `python wired_plant.py --help` runs; `docker compose config` validates; the ESPHome YAML passes `esphome config` (with a filled-in local `secrets.yaml`); the README renders cleanly on GitHub.

## Blog post 1 outline (draft in `_drafts/`)

Working title: **"Rhizome, part 1: building a plant-sensing hub on a Raspberry Pi 5"**

1. Why: the 4-stage robot vision, and why sensing comes first
2. Parts list with costs, and why Pi 5 2GB/4GB over Pi 4 kits at 2026 prices. *[photo: flat lay of every part; MCP3008 next to a coin]*
3. Headless Pi setup: Imager, Lite 64-bit, key-only SSH. Gotcha: **paste the key's contents, not its path**; the "host identification changed" warning after a re-flash. *[screenshots: Imager settings (blur Wi-Fi), first SSH prompt; photos: bare Pi, fan connector, finished case]*
4. Networking basics with a fixed IP: subnet, gateway, DHCP, NAT, DNS vs mDNS, and how each maps to a cloud VPC. *[optional: AirPort reservation screenshot, MAC/IP blurred]*
5. The MQTT backbone: why MQTT (and not Kafka) at the edge; topic design
6. Wired test plant: why the Pi needs an ADC; MCP3008 wiring; calibration. *[photos: breadboard from above and at an angle; sensor in a pot]*
7. Going wireless: the same plant as an ESP32/ESPHome node, same topic, unbroken history
8. Home Assistant in Docker as the dashboard and alerts. *[screenshot: dashboard; phone showing a reading]*
9. What's next: the robot reads the same topics through a C++ ROS2 bridge

Leave `TODO` placeholders where photos and real numbers go.

## Out of scope for this session

ROS2 and the robot, the Kafka simulation, the watering module, Pi-hole, Rust. Don't scaffold those.


