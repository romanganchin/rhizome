---
layout: post
title: "Phase 1 (2/3): A headless Pi, a message broker and one wired plant"
series: phase-1
part: 2
description: "Setting up a Raspberry Pi 5 over SSH, giving it a fixed address, running Mosquitto, and wiring the first soil sensor through an MCP3008."
tags: [raspberry-pi, networking, mqtt, electronics]
---

{% include series-nav.html %}
{% include reading-time.html %}

<!-- DRAFT. Move to _posts/YYYY-MM-DD-phase-1-part-2-wired-setup.md to publish. -->

TODO: one or two sentences linking back to part 1.

## Getting a headless Pi on the network

"Headless" means no monitor or keyboard: the Pi is set up entirely over SSH
from the Mac.

![The bare Raspberry Pi 5, sitting on its case box]({{ "/assets/images/pi5-bare.jpg" | relative_url }})

![The case laid out before assembly: base, lid, fan frame, heatsink, rubber feet and the Pi]({{ "/assets/images/pi5-case-parts.jpg" | relative_url }})

TODO: a sentence on assembly: the heatsink goes on the SoC, and the fan
plugs into the 4-pin FAN header next to the USB ports.

- Raspberry Pi Imager → Raspberry Pi OS Lite (64-bit), with hostname
  `rhizome-hub`, user `rhizome`, and public-key SSH set in advance.
- **Gotcha:** the SSH field wants the *contents* of the public key
  (`ssh-ed25519 AAAA...`), not the path to the file. Pasting the path gives a
  Pi that refuses every login.
- **Gotcha:** after re-flashing the card, SSH warns that the "remote host
  identification has changed". The Pi generated new host keys, so the Mac's
  `known_hosts` entry is stale: `ssh-keygen -R rhizome-hub.local`.

![First SSH login]({{ "/assets/images/ssh_success.png" | relative_url }})

## A fixed address on the home network

TODO: write this section. Points to cover:

- **Subnet:** `10.0.1.0/24`, the 254 addresses on my home network.
- **Gateway:** `10.0.1.1`, the router, the way out to the internet.
- **DHCP:** the router hands out addresses; a *reservation* ties the Pi's MAC
  address to `10.0.1.168` so it never changes.
- **NAT:** many private addresses share one public IP.
- **DNS vs mDNS:** `rhizome-hub.local` resolves on the LAN without a DNS server.
- How each maps to a cloud VPC: subnets, route tables, NAT gateway, private DNS.

> **Decision:** a DHCP reservation on the router, not a static IP set on the Pi.
> **Why:** the router stays the one place that hands out addresses, so nothing
> can accidentally get the same one.

## Mosquitto: the message broker

Mosquitto is the MQTT broker: every sensor publishes to it, and anything that
wants the readings subscribes to it. It runs directly on the Pi:

```bash
sudo apt install mosquitto mosquitto-clients
sudo mosquitto_passwd -c /etc/mosquitto/passwd rhizome
```

By default, Mosquitto 2 only accepts connections from the Pi itself [1]. One small
file in `/etc/mosquitto/conf.d/` opens it to the home network, with a password
required:

```
listener 1883
allow_anonymous false
password_file /etc/mosquitto/passwd
```

The password file is readable only by the `mosquitto` user and its group
(`chmod 640`), and the password itself never appears in a command: it goes in
an environment variable first (`read -s MQTT_PASS && export MQTT_PASS`).

The first test: publish a number in one terminal, and watch it arrive in
another.

![mosquitto_pub sends 42 on the left; mosquitto_sub receives it on the right]({{ "/assets/images/pub_sub_works.png" | relative_url }})

**Gotcha:** publishing from the Mac failed with a cryptic `Bad file
descriptor`, while `nc` could reach port 1883 just fine. The cause was macOS's
**Local Network** privacy permission: I'd clicked "Don't Allow" when my editor
first asked, so programs run from its terminal couldn't reach anything on the
LAN. System Settings → Privacy & Security → Local Network fixes it.

## One wired plant and a glass of water

The Raspberry Pi has no analog inputs: its GPIO pins only see "on" or "off".
A capacitive soil sensor outputs a *voltage* that falls as the soil gets
wetter, so something has to turn that voltage into a number. That's the job of
the **MCP3008**, an 8-channel, 10-bit analog-to-digital converter (ADC) that
talks to the Pi over **SPI**, a four-wire serial bus [2]:

| MCP3008 pin | Pi pin | Job |
|---|---|---|
| 13 CLK | 23 (SCLK) | the clock that sets the pace |
| 11 DIN | 19 (MOSI) | the Pi asks for a channel |
| 12 DOUT | 21 (MISO) | the chip sends the reading back |
| 10 CS | 24 (CE0) | "I'm talking to *you*" |

Everything runs at **3.3 V**. The Pi's GPIO pins are 3.3 V only [3], and nothing
goes near the two 5 V pins sitting right next to the 3.3 V one.

![Breadboard wiring: Pi 5 → MCP3008 → soil sensor]({{ "/assets/diagrams/wiring-mcp3008.png" | relative_url }})

![Raspberry Pi 40-pin header with the six pins used here highlighted]({{ "/assets/diagrams/gpio-pinout.png" | relative_url }})

SPI is off by default on Raspberry Pi OS [4]: `sudo raspi-config nonint do_spi 0`
turns it on, and `/dev/spidev0.0` appears.

![The wired setup: Pi 5 with the case open, the MCP3008 on a breadboard, and a sensor ready for calibration]({{ "/assets/images/wired-plant-setup.jpg" | relative_url }})

**Calibration.** Every cheap capacitive sensor reads a little differently, so
each one gets its own two numbers: *dry* (in air) and *wet* (in a glass of
water). With the MCP3008's 0–1023 range at 3.3 V, my sensors read **in the
800s dry** and **mid-400s to low 500s wet**, about 300+ steps of usable range.
`calibrate.py` reads all eight channels at once, so a whole batch of sensors
can be tested together; the ones that barely change between air and water
get set aside.

![A batch of capacitive sensors wired to the MCP3008 on the breadboard, ready to be tested together]({{ "/assets/images/sensor-batch-breadboard.jpg" | relative_url }})

Moisture % is a straight line between those two points (dry = 0 %,
wet = 100 %), clamped to 0–100. Water is wetter than any soil, so a
freshly watered pot reads around 70–90 %, not 100 %. Each published reading is
the median of 9 samples, which smooths out the ADC's jitter.

<div style="display: flex; flex-wrap: wrap; gap: 1.5rem; align-items: center;">
  <video src="{{ "/assets/videos/calibration-water-dip.mp4" | relative_url }}" autoplay muted playsinline loop width="260"></video>
  <img src="{{ "/assets/images/calibration-readings.png" | relative_url }}" alt="calibrate.py output: readings around 827 in air, a few jumpy values while dipping, then around 387 in water" width="215">
</div>

*The first sensor's calibration: about 827 in air, about 387 in water, so I calibrated it as dry = 830 and wet = 390. Cheers.*

**Gotcha:** how deep the sensor goes into the water changes the wet reading.
A deeper dip later read 322 instead of 387, so now every sensor is dipped to
the same marked line and held for 10–15 seconds.

![The first plant on the system: the hoya, with its sensor wired back to the breadboard and the Pi]({{ "/assets/images/hoya-wired-sensor-in-pot.jpg" | relative_url }})

## What's next

The wired plant works, but wires don't scale to a room full of pots. Part 3
cuts them: an ESP32 in every pot sending readings over Wi-Fi, Home Assistant
as the dashboard, and the first alert on my phone. TODO: link to part 3.

## References

1. Eclipse Mosquitto, "Migrating from 1.x to 2.0." <https://mosquitto.org/documentation/migrating-to-2-0/>
2. Microchip Technology, "MCP3008" product page and datasheet. <https://www.microchip.com/en-us/product/MCP3008>
3. Raspberry Pi Ltd, "Raspberry Pi hardware: GPIO." <https://www.raspberrypi.com/documentation/computers/raspberry-pi.html>
4. SparkFun, "Raspberry Pi SPI and I2C Tutorial: SPI on Pi." <https://learn.sparkfun.com/tutorials/raspberry-pi-spi-and-i2c-tutorial/spi-on-pi>
