---
layout: post
title: "Rhizome, part 1: building a plant-sensing hub on a Raspberry Pi 5"
description: Soil moisture sensors, an MCP3008, MQTT and Home Assistant: the sensing layer for a plant-care robot.
tags: [raspberry-pi, mqtt, esphome, home-assistant]
---

<!-- DRAFT. Move to _posts/YYYY-MM-DD-part-1-sensing-hub.md to publish. -->

## Why a robot needs eyes first

Rhizome's end goal is a robot that looks after my plants on its own. It gets
there in four phases:

1. **Sensing:** every pot reports its soil moisture to a hub.
2. **Mobility:** a ROS2 rover that maps the room and drives to the plant that
   needs attention.
3. **Watering:** a pump and reservoir carried on the rover.
4. **Manipulation:** an arm and a camera to aim the water at any pot.

Sensing comes first because everything else depends on it. A robot that
can drive to a plant is useless if it doesn't know which plant is thirsty.
This phase is also useful on its own: by the end of it, my phone tells me
when to water.

![How the sensing layer fits together: sensors in pots, the Pi hub, and the dashboard]({{ "/assets/diagrams/sensing-overview.png" | relative_url }})

TODO: one paragraph on the plants themselves and why I started this.

## Parts, and why a Pi 5

![Everything for the hub, still in the boxes: Pi 5, case, 27 W power supply, microSD card, ESP32 boards, MCP3008s, sensors and a breadboard kit]({{ "/assets/images/parts-flat-lay.jpg" | relative_url }})

TODO (optional): close-up of the MCP3008 next to a coin for scale.

| Part | Qty | Cost |
|---|---|---|
| Raspberry Pi 5 (4GB) | 1 | TODO |
| Raspberry Pi 5 case (with fan) | 1 | TODO |
| Raspberry Pi 27W USB-C power supply | 1 | TODO |
| SanDisk Ultra 64GB microSD card | 1 | TODO |
| ELEGOO ESP32 dev boards (ESP-WROOM-32, USB-C) | 3 | TODO |
| AITRIP capacitive soil moisture sensors v1.2 | 10 | TODO |
| MCP3008-I/P 8-channel 10-bit ADC | 2 | TODO |
| Breadboard and jumper wire kit | 1 | TODO |
| **Total** | | **TODO** |

TODO: why a Pi 5 2GB/4GB over a Pi 4 kit at 2026 prices (real numbers).

## Headless Pi setup

"Headless" means no monitor or keyboard: the Pi is set up entirely over SSH
from the Mac.

- Raspberry Pi Imager → Raspberry Pi OS Lite (64-bit), with hostname
  `rhizome-hub`, user `rhizome`, and public-key SSH set in advance.
- **Gotcha:** the SSH field wants the *contents* of the public key
  (`ssh-ed25519 AAAA...`), not the path to the file. Pasting the path gives a
  Pi that refuses every login.
- **Gotcha:** after re-flashing the card, SSH warns that the "remote host
  identification has changed". The Pi generated new host keys, so the Mac's
  `known_hosts` entry is stale: `ssh-keygen -R rhizome-hub.local`.

TODO: screenshot: Imager settings (blur the Wi-Fi details).

![First SSH login]({{ "/assets/images/ssh_success.png" | relative_url }})

![The bare Raspberry Pi 5, sitting on its case box]({{ "/assets/images/pi5-bare.jpg" | relative_url }})

![The case laid out before assembly: base, lid, fan frame, heatsink, rubber feet and the Pi]({{ "/assets/images/pi5-case-parts.jpg" | relative_url }})

TODO: a sentence on assembly: the heatsink goes on the SoC, and the fan
plugs into the 4-pin FAN header next to the USB ports.

TODO: photos: fan plugged into the FAN header; finished case.

## Networking basics, with a fixed IP

TODO: write this section. Points to cover:

- **Subnet:** `10.0.1.0/24`, the 254 addresses on my home network.
- **Gateway:** `10.0.1.1`, the AirPort, the way out to the internet.
- **DHCP:** the router hands out addresses; a *reservation* ties the Pi's MAC
  address to `10.0.1.168` so it never changes.
- **NAT:** many private addresses share one public IP.
- **DNS vs mDNS:** `rhizome-hub.local` resolves on the LAN without a DNS server.
- How each maps to a cloud VPC: subnets, route tables, NAT gateway, private DNS.

TODO (optional): AirPort reservation screenshot, MAC and IP blurred.

## The MQTT backbone

TODO: why MQTT and not Kafka at the edge (tiny clients, one broker on a Pi,
last-will messages, retained state; Kafka shines at high-volume durable logs,
not 3 sensors on Wi-Fi).

Topic design:

| Topic | Payload |
|---|---|
| `rhizome/plant/<plant_id>/moisture` | `41.5` |
| `rhizome/plant/<plant_id>/moisture_raw` | `612` |
| `rhizome/plant/<plant_id>/status` | `online` / `offline` (retained) |

![mosquitto_pub and mosquitto_sub talking through the broker]({{ "/assets/images/pub_sub_works.png" | relative_url }})

**Gotcha:** publishing from the Mac failed with a cryptic `Bad file
descriptor`, while `nc` could reach port 1883 just fine. The cause was macOS's
**Local Network** privacy permission: I'd clicked "Don't Allow" when my editor
first asked, so programs run from its terminal couldn't reach anything on the
LAN. System Settings → Privacy & Security → Local Network fixes it.

## A wired test plant

The Raspberry Pi has no analog inputs: its GPIO pins only see "on" or "off".
A capacitive soil sensor outputs a *voltage* that falls as the soil gets
wetter, so something has to turn that voltage into a number. That's the job of
the **MCP3008**, an 8-channel, 10-bit analog-to-digital converter (ADC) that
talks to the Pi over **SPI**, a four-wire serial bus:

| MCP3008 pin | Pi pin | Job |
|---|---|---|
| 13 CLK | 23 (SCLK) | the clock that sets the pace |
| 11 DIN | 19 (MOSI) | the Pi asks for a channel |
| 12 DOUT | 21 (MISO) | the chip sends the reading back |
| 10 CS | 24 (CE0) | "I'm talking to *you*" |

Everything runs at **3.3 V**. The Pi's GPIO pins are 3.3 V only, and nothing
goes near the two 5 V pins sitting right next to the 3.3 V one.

![Breadboard wiring: Pi 5 → MCP3008 → soil sensor]({{ "/assets/diagrams/wiring-mcp3008.png" | relative_url }})

![Raspberry Pi 40-pin header with the six pins used here highlighted]({{ "/assets/diagrams/gpio-pinout.png" | relative_url }})

SPI is off by default on Raspberry Pi OS: `sudo raspi-config nonint do_spi 0`
turns it on, and `/dev/spidev0.0` appears.

![The wired setup: Pi 5 with the case open, the MCP3008 on a breadboard, and a sensor ready for calibration]({{ "/assets/images/wired-plant-setup.jpg" | relative_url }})

**Calibration.** Every cheap capacitive sensor reads a little differently, so
each one gets its own two numbers: *dry* (in air) and *wet* (in a glass of
water). With the MCP3008's 0–1023 range at 3.3 V, my sensors read **in the
800s dry** and **mid-400s to low 500s wet**, about 300+ steps of usable range.
`calibrate.py` reads all eight channels at once, so a whole batch of sensors
can be tested together; the ones that barely change between air and water
get set aside.

Moisture % is a straight line between those two points (dry = 0 %,
wet = 100 %), clamped to 0–100. Water is wetter than any soil, so a
freshly watered pot reads around 70–90 %, not 100 %. Each published reading is
the median of 9 samples, which smooths out the ADC's jitter.

TODO: photo or short clip of the reading dropping as the sensor goes into water.
TODO: photo of the sensor in the pot.

## Going wireless

TODO: the same plant moved to an ESP32 running ESPHome. Same topic and same
discovery `unique_id`, so the history in Home Assistant continues unbroken.
GPIO34 / ADC1 because ADC2 fights with Wi-Fi. 12-bit vs 10-bit raw values.

## Home Assistant as dashboard and alerts

TODO: Home Assistant Container in Docker, MQTT integration, discovery,
an alert automation.

![The Hoya device in Home Assistant, created automatically from the MQTT discovery message]({{ "/assets/images/ha-hoya-device.png" | relative_url }})

Nothing here was configured by hand: the device name, the "Plant moisture sensor
by Rhizome" label and both sensors all come from the discovery message the
Python script published. The sensors read **Unavailable** until the plant's
`status` topic says `online`, which is the availability check doing its job.

Once the plant reports `online` and sends a reading, the same page comes alive:

![The Hoya device live: moisture 100 % with the raw reading below it]({{ "/assets/images/ha-hoya-live.png" | relative_url }})

TODO: history graph after a day of readings. Photo: phone showing a reading / notification.

## What's next

Phase 2 is the robot itself: a small six-wheeled base with a LiDAR and its
own Pi 5, driven by ROS2 code I write in C++. It reads these same topics
through a C++ bridge node, so the sensors don't change at all. The goal for
part 2 is a short clip of it driving itself to a thirsty plant, checking the
soil, and doing a dry run of watering it, with a pretend pump standing in for
the real one until part 3. TODO: link to part 2.
