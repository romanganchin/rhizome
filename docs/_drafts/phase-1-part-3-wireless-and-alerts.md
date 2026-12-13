---
layout: post
title: "Phase 1 (3/3): Wireless sensor nodes and a phone that tells me to water"
series: phase-1
part: 3
description: "ESP32 sensor nodes over Wi-Fi, Home Assistant as the dashboard, phone alerts, and what ten days of soil data showed."
tags: [esp32, esphome, mqtt, home-assistant]
---

{% include series-nav.html %}
{% include reading-time.html %}

<!-- DRAFT. Move to _posts/YYYY-MM-DD-phase-1-part-3-wireless-and-alerts.md to publish. -->

TODO: one or two sentences linking back to part 2.

## Cutting the wires: an ESP32 in every pot

TODO: in your words. Points to cover: the same plant moved from the wired
MCP3008 to an ESP32 running ESPHome; one small board and one USB charger per
pot; flashed once over USB, then updated over Wi-Fi.

![The monstera's wireless node: the sensor in the pot and an ESP32 powered from a USB power strip]({{ "/assets/images/monstera-esp32-node.jpg" | relative_url }})

Each node is one YAML file built from a shared template: the plant's name,
its two calibration numbers, and how often to report (every 5 minutes).
The sensor goes on **GPIO34**, because the ESP32's other group of analog pins
(ADC2) stops working while Wi-Fi is on [1]. The ESP32 reads 0–4095 [1] instead of the
MCP3008's 0–1023, so each sensor is calibrated again: the monstera's reads
about 3300 in air and 1100 in water.

> **Decision:** the node publishes to **the same topic** the wired plant used,
> with the same IDs.
> **Why:** nothing downstream had to change, and the hoya's history in Home
> Assistant continues unbroken from the wired test to the ESP32.

**The bug that taught me the most.** The second node connected fine, but never
showed up in Home Assistant. Its "here I am" message (Home Assistant calls it
*discovery* [2]) was sent the instant the node connected, a moment before the
connection was actually ready, and was silently dropped. The fix was two lines:
wait until the connection reports ready, then 2 more seconds, then announce.
TODO: a sentence on how you found it (subscribing to the topic and seeing
`online` but no discovery message).

## Home Assistant: from numbers to a phone alert

TODO: Home Assistant Container in Docker on the Pi, connected to the broker.

![The Hoya device in Home Assistant, created automatically from the MQTT discovery message]({{ "/assets/images/ha-hoya-device.png" | relative_url }})

Nothing here was configured by hand: the device name, the "Plant moisture sensor
by Rhizome" label and both sensors all come from the discovery message. The
sensors read **Unavailable** until the plant's `status` topic says `online`,
which is the availability check doing its job [2].

Once the plant reports `online` and sends a reading, the same page comes alive:

![The Hoya device live: moisture 100 % with the raw reading below it]({{ "/assets/images/ha-hoya-live.png" | relative_url }})

The alert is one Home Assistant automation for all plants: when a plant's
moisture **crosses** below its own threshold [3] and stays there for 30 minutes,
send a notification to my phone. Each plant gets its own threshold (the hoya
at 30 %, the dracaena at 25 %), and the 30-minute wait stops one noisy reading
from setting it off.

![The first real alert on my lock screen: "Water the Hoya", while So Cool by Caamp happened to be playing]({{ "/assets/images/ha-phone-alert-hoya.jpg" | relative_url }})

**Gotcha:** testing an alert is harder than it looks. Home Assistant's "Run
actions" button skips the trigger, so a message that uses the reading fails,
and faking a value in Developer Tools doesn't count as a crossing. What worked:
publishing readings by hand with `mosquitto_pub`, which follows exactly the
path a real sensor takes.

> **Decision:** Home Assistant instead of the hand-built dashboard from my first
> plan.
> **Why:** history, charts, a phone app and alerts came for free, so my time
> went into the sensors and, next, the robot.
> **Trade-off:** less code of my own in this part. The robot is where the C++
> work lives.

## What ten days of data showed

![Ten days of soil moisture for the dracaena, hoya and monstera in Home Assistant, with each watering showing as a jump]({{ "/assets/images/ha-history-10-days.png" | relative_url }})

- **Every watering is a sharp jump**, followed by a slow slide as the soil
  dries. The hoya went from about 92 % to 71 % over a week.
- **The monstera barely moved.** It sat near 80 % for days, because its
  plastic pot sits inside a decorative one with no drainage, so the runoff
  stayed at the bottom. The sensor found a watering problem I didn't know I had.
- TODO: anything else you noticed.

## What I planned vs. what I built

These are my two planning sketches from the first week:

![My first plan: three sensors wired to an MCP3008 on a Raspberry Pi, a Python script saving readings to SQLite, and a hand-built dashboard]({{ "/assets/diagrams/sensing-overview.png" | relative_url }})

![My second plan: ESP32-C3 nodes in each pot sending readings over Wi-Fi to the Pi, still saving to SQLite with a FastAPI dashboard]({{ "/assets/diagrams/wireless-nodes.png" | relative_url }})

| | First plans | What I built |
|---|---|---|
| Hub | Raspberry Pi 4 | Raspberry Pi 5 |
| Sensor to hub | Wires to an MCP3008, then ESP32-C3 nodes | Classic ESP32 node per plant, over Wi-Fi |
| Messages | Python writing straight to SQLite | MQTT, through Mosquitto on the Pi |
| Dashboard and alerts | Hand-built web page (later FastAPI) | Home Assistant, with phone alerts |
| Extra sensors | DHT22 temperature and humidity | Dropped for now |

None of it was wasted. The wired version got one plant reporting real numbers
in an evening and taught me ADCs, SPI and calibration. After that, each change
swapped one piece behind the same MQTT topic. Start with the simplest thing
that produces a real reading, then replace parts once you know which ones
matter.

## Next: the robot

Phase 2 is the robot itself: a small six-wheeled base with a LiDAR and its
own Pi 5, driven by ROS2 code I write in C++. It reads these same topics
through a C++ bridge node, so the sensors don't change at all. The goal for
the first Phase 2 post is a short clip of it driving itself to a thirsty plant, checking the
soil, and doing a dry run of watering it, with a pretend pump standing in for
the real one until the watering phase. 

## References

1. Espressif Systems, "ESP-IDF Programming Guide: Analog to Digital Converter (ESP32)." <https://docs.espressif.com/projects/esp-idf/en/v4.3-beta3/esp32/api-reference/peripherals/adc.html>
2. Home Assistant, "MQTT Sensor" (discovery and availability). <https://www.home-assistant.io/integrations/sensor.mqtt/>
3. Home Assistant, "Numeric state crossed threshold" trigger. <https://www.home-assistant.io/triggers/numeric_state/>
