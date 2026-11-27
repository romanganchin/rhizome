---
layout: post
title: "Rhizome, part 1: building a plant-sensing hub on a Raspberry Pi 5"
description: Soil moisture sensors, an MCP3008, MQTT and Home Assistant: the sensing layer for a plant-care robot.
tags: [raspberry-pi, mqtt, esphome, home-assistant]
---

<!-- DRAFT. Move to _posts/YYYY-MM-DD-part-1-sensing-hub.md to publish. -->

## Why a robot needs eyes first

Rhizome's end goal is a robot that looks after my plants on its own. It gets
there in four stages:

1. **Sensing:** every pot reports its soil moisture to a hub.
2. **Mobility:** a ROS2 rover that knows which plant needs attention.
3. **Watering:** a pump and reservoir on the rover.
4. **Manipulation:** an arm.

Sensing comes first because everything else depends on it. A robot that
can drive to a plant is useless if it doesn't know which plant is thirsty.
This stage is also useful on its own: by the end of it, my phone tells me
when to water.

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

## A wired test plant

TODO: why the Pi needs an ADC (no analog inputs); the MCP3008 over SPI;
wiring at 3.3 V only; calibration (dry in air vs wet in water: TODO real
numbers); median of 9 samples.

TODO: photos: breadboard from above and at an angle; sensor in a pot.

## Going wireless

TODO: the same plant moved to an ESP32 running ESPHome. Same topic and same
discovery `unique_id`, so the history in Home Assistant continues unbroken.
GPIO34 / ADC1 because ADC2 fights with Wi-Fi. 12-bit vs 10-bit raw values.

## Home Assistant as dashboard and alerts

TODO: Home Assistant Container in Docker, MQTT integration, discovery,
an alert automation.

TODO: screenshot: dashboard. Photo: phone showing a reading / notification.

## What's next

The robot will read these same topics through a C++ ROS2 bridge node: the
sensors don't change at all. TODO: link to part 2.
