# Rhizome: project context

## Project in one paragraph

Rhizome is an autonomous plant-care robot built in versions. **v0 (this session's scope) is sensing:** the sensors collect data and send a notification, and Roman is the robot that waters the plants. Soil moisture readings travel from plant pots to a Raspberry Pi hub over MQTT, and Home Assistant shows them and sends alerts. Later versions: **v1** a ROS2 Jazzy mobile robot in C++ (Waveshare UGV02 base, RPLIDAR, its own Pi 5; the hub stays put) that reads the same MQTT topics through a C++ bridge node; **v2** watering carried on the robot (peristaltic pump, reservoir, fixed nozzle boom, closed-loop dosing); **v3** an arm with a wrist camera and Gemini vision to aim the nozzle at every pot. The repo also hosts the project blog on GitHub Pages. The goal is a portfolio piece for C++/ROS2/systems interviews by March 2027, so code should be clean, small and well-commented, and the README should read well.

## Current state (Nov 27, 2026)

**Hub: Raspberry Pi 5 (4GB)**, in the official case with a fan
- Raspberry Pi OS Lite (64-bit), fully updated
- Hostname `rhizome-hub`, user `rhizome`, key-only SSH from the Mac (`ssh rhizome@rhizome-hub.local`)
- Static IP via DHCP reservation, on an Apple AirPort network. **The repo and blog use `192.168.1.50` (subnet `192.168.1.0/24`, gateway `192.168.1.1`) as a stand-in;** the real address is in `nodes/esphome/secrets.yaml` (gitignored), and `rhizome-hub.local` always works
- **Mosquitto is installed and working (Nov 21):** `/etc/mosquitto/conf.d/rhizome.conf` contains `listener 1883`, `allow_anonymous false` and `password_file /etc/mosquitto/passwd`; MQTT user `rhizome`; tested from the Pi itself and from the Mac (`192.168.1.50`)
- **SPI enabled (Nov 27);** MCP3008 wired on the breadboard per the table below, sensors on CH0–CH3; `calibrate.py` verified on real hardware: dry readings in the 800s, wet mid-400s to low 500s
- Repo cloned on the Pi at `~/rhizome`; wired-plant venv at `hub/wired-plant/.venv` (created with `--system-site-packages`)
- Not done yet: real `config.yaml` + `~/.config/rhizome/mqtt.env`, `wired_plant.py` against the broker, the systemd service, Docker, Home Assistant

**Repo:** https://github.com/romanganchin/rhizome (public), GitHub Pages blog at https://romanganchin.github.io/rhizome/ (v0 posts, parts 1–3, still in `docs/_drafts/`).

**ROS 2 dev environment (Mac):** Ubuntu 24.04 ARM64 VM in UTM (QEMU, 8 GB, 6 cores, bridged on `en0`, display card `virtio-gpu-pci`), ROS 2 Jazzy desktop installed, turtlesim working. ROS 2 work is out of scope for this repo until v1.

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

## AI disclosure in blog posts

The blog is transparent about AI help. Every post ends with `{% include ai-note.html %}` as its last line, below References, which links to the `/ai/` page (`docs/ai.md`).
- Wrap any passage an agent drafts in a dotted-underline `<span>` followed by `<sup>[AI]</sup>` (copy the exact markup from an existing post). When an agent rewords the author's own idea, don't mark it inline; add it to the "Reworded by AI" list at the bottom of the post, below the AI note.
- One marker per block: if several sentences or list items in a row are AI-written, underline them all and put a single marker at the end.
- Grammar fixes alone don't get a marker; the /ai/ page covers them.
- Never remove or downgrade a marker without the author's say-so.

## Security and privacy checks (before every commit or publish)

The repo and the blog are public. Run through this list before committing, and again before moving a post from `_drafts/` to `_posts/`.

**Secrets**
- Never commit passwords, tokens or keys. These files hold real values and must stay gitignored: Mosquitto `passwd`, ESPHome `secrets.yaml`, `hub/wired-plant/config.yaml`, `~/.config/rhizome/mqtt.env`, any `*.env`. Commit `*.example` versions with placeholders instead.
- Before committing, read `git status` and `git diff --cached`, and search the staged changes for words like `password`, `pass`, `token`, `key`, `secret`. A variable name like `$MQTT_PASS` is fine; a value is not.
- Commands in docs and posts use environment variables (`-P "$MQTT_PASS"`), never a typed-in password.

**Network details**
- Docs, posts and screenshots use **stand-in addresses**: Pi `192.168.1.50`, Mac `192.168.1.51`, network `192.168.1.0/24`, router `192.168.1.1`. The real addresses live only in gitignored files.
- Never publish the home's **public** IP address.
- Never suggest port-forwarding 1883 (MQTT) or 8123 (Home Assistant) on the router. Both stay reachable only inside the home network.

**Images and video**
- Look at every image before it is committed, not just its file name. Terminal screenshots can show addresses (for example SSH's "Last login … from <IP>" line), usernames or tokens. Phone screenshots can show notifications. Photos can show mail, screens, reflections or a window view that gives away the location.
- Strip metadata (EXIF, GPS) and resize with `tools/webify-images.sh`. Camera originals (`IMG_*`, `*.HEIC`, `*.MOV`, `raw/`) are gitignored and never committed.

**Personal information**
- Git commits use the GitHub no-reply address `16828117+romanganchin@users.noreply.github.com`, not a personal email, and the GitHub account has "Keep my email addresses private" and "Block command line pushes that expose my email" turned on. Never put a placeholder ID in that address: GitHub links commits by the number, and a wrong one credits someone else's account.
- Device names stay generic in committed files. For example, the phone alert uses the placeholder `notify.mobile_app_YOUR_PHONE`.
- When adding prices from receipts, copy only item names and prices. Leave out order numbers, addresses and delivery details.

**If something sensitive was already committed**
- Deleting it in a new commit does not remove it from git history. First change the secret (a new password, say), then remove it from history with `git filter-repo`, force-push, and reset the Pi's clone with `git fetch && git reset --hard origin/main`.
- Private home addresses (`10.x`, `192.168.x`) in old commits are harmless and not worth rewriting history for.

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
    ├── _drafts/          v0_part1.md, v0_part2.md, ... (one blog series per version)
    └── assets/           images/
```
