# Rhizome

**An autonomous plant-care robot, built in stages.** Soil sensors report to a
Raspberry Pi hub over MQTT. Later, a ROS2 rover written in C++ reads the same
topics, drives to the thirsty plant and waters it.

📝 Blog: https://romanganchin.github.io/rhizome/

## Roadmap

| Phase | What | Status |
|---|---|---|
| **1. Sensing** | Moisture sensors → ESP32 nodes → MQTT → Raspberry Pi hub → Home Assistant dashboard and phone alerts | ✅ working, write-up in progress |
| 2. Mobility | Waveshare UGV02 base with an RPLIDAR and its own Pi 5 (the hub stays put). C++ ROS2 Jazzy driver, SLAM map, Nav2 drives to a plant. A C++ bridge brings the plant topics into ROS2. Ends with a dry-run watering visit: the robot checks the plant's moisture and logs what it would pump (mock pump) | next |
| 3. Watering | 12 V peristaltic pump and a 1–1.5 L reservoir ride on the robot, with a fixed nozzle boom, replacing Phase 2's mock pump. Closed-loop dosing: pump, soak, re-read the soil, stop at the target or a safety limit | planned |
| 4. Manipulation | A 4-DOF arm replaces the boom so every plant is reachable, with a wrist camera and a vision model (Gemini) to line the nozzle up over each pot | planned |

## Architecture (Phase 1)

```mermaid
flowchart LR
    subgraph wired["Wired test plant (retired)"]
        S1[Capacitive sensor] --> ADC[MCP3008 ADC]
        ADC -- SPI --> PY[wired_plant.py]
    end
    subgraph wireless["ESPHome nodes"]
        S2[Capacitive sensor] --> ESP[ESP32]
    end
    subgraph hub["Raspberry Pi 5 hub (rhizome-hub)"]
        MQ[(Mosquitto<br/>native, :1883)]
        HA[Home Assistant<br/>Docker, :8123]
        MQ --> HA
    end
    PY -- MQTT --> MQ
    ESP -- MQTT over Wi-Fi --> MQ
    HA --> PHONE[Phone alerts]
    MQ -. Phase 2 .-> ROS[C++ ROS2 bridge<br/>on the robot]
```

The first plant was wired through an MCP3008 on the Pi as a test, then moved
to an ESP32 node that publishes to **the same topic**, so its history in Home
Assistant continued unbroken. Every plant is now an ESP32 node; there are no
wired plants in the final setup.

## Hardware

| Part | Qty | Notes |
|---|---|---|
| Raspberry Pi 5 (4GB) | 1 | Official case with fan, Raspberry Pi OS Lite 64-bit |
| ELEGOO ESP32 dev board | 3 | Classic ESP-WROOM-32, 30-pin, USB-C, CP2102 |
| AITRIP capacitive soil moisture sensor v1.2 | 10 | 3.3–5.5 V, analog out |
| MCP3008-I/P | 2 | 8-channel, 10-bit ADC over SPI |
| Breadboard and jumper wires | 1 | HUAREW kit |

## Wiring

**MCP3008 → Pi 5 (SPI0, CE0).** Everything runs at 3.3 V; nothing goes on
the 5 V pins (2 and 4).

![Breadboard wiring: Pi 5 → MCP3008 → soil sensor](docs/assets/diagrams/wiring-mcp3008.png)

| MCP3008 pin | Connects to |
|---|---|
| 16 VDD, 15 VREF | 3.3V (Pi pin 1) via the + rail |
| 14 AGND, 9 DGND | GND (Pi pin 6) via the − rail |
| 13 CLK | Pi pin 23 (GPIO11 SCLK) |
| 12 DOUT | Pi pin 21 (GPIO9 MISO) |
| 11 DIN | Pi pin 19 (GPIO10 MOSI) |
| 10 CS | Pi pin 24 (GPIO8 CE0) |
| 1 CH0 | Sensor AOUT |

Sensor VCC → + rail (3.3V), sensor GND → − rail.

**ESP32 node:** sensor VCC → 3V3, GND → GND, AOUT → **GPIO34** (an ADC1 pin;
ADC2 pins don't work while Wi-Fi is on).

![Wireless sensor nodes: how they connect and are powered](docs/assets/diagrams/wireless-nodes.png)

**Calibration:** higher raw = drier. Each sensor gets its own *dry* (in air)
and *wet* (in water) value; percent is a linear map from dry = 0 % to
wet = 100 %, clamped to 0–100.

## MQTT conventions

Every publisher (Python script, ESPHome nodes, later the ROS2 bridge) follows
this table.

| Topic | Payload | Retained |
|---|---|---|
| `rhizome/plant/<plant_id>/moisture` | Moisture % as a plain number, e.g. `41.5` | no |
| `rhizome/plant/<plant_id>/moisture_raw` | Raw ADC reading as a plain number | no |
| `rhizome/plant/<plant_id>/status` | `online` / `offline` (birth + last will) | yes |
| `homeassistant/sensor/<plant_id>_moisture/config` | Home Assistant discovery JSON | yes |
| `homeassistant/sensor/<plant_id>_moisture_raw/config` | Home Assistant discovery JSON (diagnostic) | yes |

- `plant_id` is lowercase with hyphens: `monstera`, `pothos-kitchen`.
- Readings are published every 5 minutes by default.
- Discovery `unique_id`s are `rhizome_<plant_id>_moisture[_raw]`, identical
  for every publisher, which is what keeps a plant's history intact when its
  hardware changes.

## Quick start

| Step | Where | Guide |
|---|---|---|
| 1. MQTT broker | Pi | [`hub/mosquitto/`](hub/mosquitto/README.md) |
| 2. Wired test plant | Pi | [`hub/wired-plant/`](hub/wired-plant/README.md) |
| 3. Dashboard and alerts | Pi (Docker) | [`hub/homeassistant/`](hub/homeassistant/README.md), alert in [`automations/`](hub/homeassistant/automations/plant-needs-water.yaml) |
| 4. Wireless nodes | Mac → ESP32 | [`nodes/esphome/`](nodes/esphome/README.md) |

## Repo layout

```
rhizome/
├── hub/
│   ├── mosquitto/        broker config (→ /etc/mosquitto/conf.d/)
│   ├── homeassistant/    docker-compose.yml, automations/ (phone alert)
│   └── wired-plant/      MCP3008 → MQTT test script (retired), calibration tool
├── nodes/esphome/        ESP32 plant-node template + one file per plant
├── tools/                webify-images.sh (small, metadata-free blog images)
└── docs/                 the blog (GitHub Pages, Jekyll)
```
