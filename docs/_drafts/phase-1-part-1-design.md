---
layout: post
title: "Phase 1 (1/3): Designing a plant-care robot, starting with the sensors"
series: phase-1
part: 1
description: "TODO: one-line summary in your words."
tags: [design, raspberry-pi, mqtt]
---

{% include series-nav.html %}
{% include reading-time.html %}

<!-- DRAFT. Move to _posts/YYYY-MM-DD-phase-1-part-1-design.md to publish. -->

## Why my plants need a robot

![The six plants Rhizome looks after: hoya, monstera, dracaena, pothos, aloe and ponytail palm]({{ "/assets/images/plant-lineup.jpg" | relative_url }})

TODO:
- Why you started this
- The plants, and what goes wrong now (forgetting, overwatering, guessing)

## Related work

Automatic plant watering isn't new, but most of it isn't built for a home full
of houseplants in different pots. Irrigation timers run drip lines on a fixed
schedule, and they don't consider the plant or the soil moisture [1].
Self-watering pots work the other way: a reservoir under the plant, and
capillary action pulls water up into the soil, about 4 inches above the water
line [2]. They need no electronics, but every pot needs its own reservoir, and
it still has to be refilled every week or so [2]. Bluetooth plant sensors such
as Xiaomi's Flower Care report moisture, light, temperature and fertility to a
phone app [3], but they only tell you; they don't water. The closest thing to a
robot is FarmBot, an open-source gantry that plants, waters and weeds a raised
garden bed [4], and that can use a soil sensor to adjust how much water it
gives [5]. It is built around one fixed bed, not pots spread around a room.

TODO: edit the paragraph above into your own voice.

TODO: fill in after checking each one (yes / no / partly):

| Approach | Measures the soil? | Waters by itself? | Waters on need, not a schedule? | Many pots, one device? | Fits indoor houseplants? |
|---|---|---|---|---|---|
| Drip irrigation on a timer | | | | | |
| Self-watering pots | | | | | |
| Soil sensor + phone app | | | | | |
| Garden robot (FarmBot) | | | | | |
| **Rhizome** | | | | | |

TODO: links to each one's own page, or your own photos if you have any.

## How Rhizome is different

TODO: what Rhizome does that those don't. Ideas:
- One robot that travels to many pots, instead of plumbing each one
- Waters on measured need, per plant, not on a schedule
- Built in phases, each one useful on its own

The four phases:

1. **Sensing:** every pot reports its soil moisture to a hub.
2. **Mobility:** a ROS2 rover that maps the room and drives to the plant that
   needs attention.
3. **Watering:** a pump and reservoir carried on the rover.
4. **Manipulation:** an arm and a camera to aim the water at any pot.

TODO: why sensing comes first.

## The constraints

TODO: time per week, the March 2027 deadline, budget, which plants the robot
can reach.

## The first plan

![My first plan: three sensors wired to an MCP3008 on a Raspberry Pi, a Python script saving readings to SQLite, and a hand-built dashboard]({{ "/assets/diagrams/sensing-overview.png" | relative_url }})

TODO: why you started this simple. (Part 3 compares it with what you built.)

## Parts, and why a Pi 5

![Everything for the hub, still in the boxes: Pi 5, case, 27 W power supply, microSD card, ESP32 boards, MCP3008s, sensors and a breadboard kit]({{ "/assets/images/parts-flat-lay.jpg" | relative_url }})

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

TODO:
- Why a Pi 5 over a Pi 4
- Why capacitive sensors over resistive ones

## Why MQTT

TODO: why MQTT and not Kafka or a database the sensors write to.

The topics every part of the system uses:

| Topic | Payload |
|---|---|
| `rhizome/plant/<plant_id>/moisture` | `41.5` |
| `rhizome/plant/<plant_id>/moisture_raw` | `612` |
| `rhizome/plant/<plant_id>/status` | `online` / `offline` (retained) |

## Limitations and future work

TODO: where this design falls short, and ideas to make it better. Ideas:
- One sensor per pot measures one spot at one depth
- Every sensor needs its own calibration, and readings drift
- Each node needs Wi-Fi and a USB power cable
- Phase 1 only tells you; a person still waters
- Ideas: battery nodes with deep sleep, faster readings while watering,
  the robot (Phases 2–4)

TODO: one or two sentences pointing to part 2 (headless Pi, the broker, the
first wired plant).

## References

1. W. B. Smith, "Landscape Irrigation Equipment Part 6: Timers & Controllers," Clemson Cooperative Extension, Home & Garden Information Center. <https://hgic.clemson.edu/factsheet/landscape-irrigation-equipment-part-6-timers-controllers/>
2. S. Higgins, "Self-Watering Wicking Container" (AEN-157), University of Kentucky Cooperative Extension, revised April 2024. <https://publications.ca.uky.edu/files/AEN157.pdf>
3. "Flower Care," app listing, Apple App Store. <https://apps.apple.com/app/flower-care/id1095274672>
4. "FarmBot," FAO Agritech Observatory. <https://agritechobservatory.review.fao.org/en/farmbot>
5. "FarmBot: Robotics, Analytics, and Sustainability," UConn Innovate Labs, March 2021. <https://innovatelabs.business.uconn.edu/2021/03/24/farmbot-robotics-analytics-and-sustainability>
