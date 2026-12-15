---
layout: post
title: "v1, part 1: TODO"
series: v1
part: 1
description: "TODO"
tags: [design, raspberry-pi, ros2]
---

{% include reading-time.html %}

**Table of contents**
* TOC
{:toc}

<!-- DRAFT. Move to _posts/YYYY-MM-DD-v1_part1.md to publish. -->

## Recap

<!-- TODO: one paragraph on where v0 left off (sensors -> MQTT -> Home Assistant alerts, I'm still the robot). -->

## The plan

<!-- TODO: v1 deliverable = the robot drives itself to one plant (Nav2 reaches a waypoint). No water yet. -->

## Design

<!-- TODO: chassis choice (UGV02 vs. UGV Rover / M2 / DIY / Yahboom), LiDAR on a top plate, everything off the 3S pack. -->

### Where everything runs

The robot gets its own Raspberry Pi 5. The hub stays where it is, running Mosquitto and Home Assistant, so a robot reboot never takes down the plant alerts. The robot is just one more client of the broker, like the sensors.

That gave me a simple rule for every later feature: the robot only runs what it needs to move and water safely, and anything heavier lives somewhere else and talks to it over MQTT.

| Job | Runs on | Why there |
|---|---|---|
| Motors, wheel odometry | UGV02's ESP32 | Ships that way; the Pi talks to it over serial |
| LiDAR driver, SLAM, Nav2 | Robot Pi | Needs the sensor and a steady control loop |
| Watering logic and safety limits | Robot Pi | Has to keep working if Wi-Fi drops |
| Broker, alerts, history | Hub Pi | Already there from v0 |
| RViz, simulation, development | Mac (UTM VM) | Heavy, and only needed while I'm working on it |

### LiDAR, not a depth camera

I went with a 2D LiDAR (RPLIDAR A1) instead of a 3D depth camera for navigation:

* **It sees all the way around.** A depth camera sees maybe 90° in front of it. Facing a blank wall or spinning in place, SLAM has nothing to match against. The LiDAR sees every wall, all the time.
* **It's cheap to process.** A scan is a few hundred points. A depth camera produces hundreds of thousands of points per frame, which a Pi has to downsample hard.
* **It's what the ROS2 tools expect.** slam_toolbox, AMCL and Nav2's defaults are built around a 2D laser scan.
* **Lighting matters less.** Stereo cameras struggle with plain white walls, and infrared ones get washed out by sunlight. My plants live by the windows.

The downside is that a 2D LiDAR only sees one horizontal slice: a table edge, a cable or a low leaf above or below it is invisible. A depth camera is great at exactly that, and at finding a pot rim, so it's a likely v2 addition next to the LiDAR, not instead of it.

### 4 GB on the robot

I almost bought the 8 GB Pi for the robot "just in case." But the 8 GB board costs $65 more than the 4 GB ($175 vs. $110) after this year's memory-driven price rises [[1]](#ref-1), and when I listed what the robot will actually run (the serial driver, the LiDAR node, SLAM, Nav2 and the MQTT bridge, all headless), it came to roughly 2–2.5 GB.

The things that would really need more memory all have better homes:

* **Compiling C++ on the Pi** can run out of memory on 4 GB. I'll build in the VM, or limit parallel jobs and add swap.
* **MoveIt for the arm, a depth camera or an onboard vision model** would each push past 4 GB. None of them are in v1.

So my plan is to buy 4 GB, run the whole stack, and watch `free -h`. If it stays above ~3 GB or starts swapping, the v2 robot gets 8 GB, and this board becomes a spare.

### Planning ahead: the arm, models and voice

I also thought through the later stages, mostly to make sure v1 doesn't paint me into a corner:

* **The arm** (RoArm-M2-S) has its own ESP32 that solves the joint angles itself: I send it a target point, and it moves the wrist there [[2]](#ref-2). The robot Pi only decides *when* and *where*: unfold only when the base is parked, aim over the pot, fold back before driving. MoveIt is only needed if simple moves start hitting things.
* **Aiming the nozzle** doesn't need a big model. An AprilTag on each pot gives a millimeter-accurate position and tells the robot which plant it's looking at. A vision-language model (VLM) is more useful for open questions like "do these leaves look droopy?", and that can run on the Mac or in the cloud.
* **No LLM on the robot.** Running one on the Pi would compete with Nav2 for CPU and memory, heat it up and drain the battery, and replies would be slow anyway.
* **Talking to the robot** goes through the existing broker instead: I talk to the Mac, speech-to-text and a local LLM turn it into a fixed command like `{"action": "water", "plant": "monstera"}`, it's published over MQTT, and the robot reports back. The robot checks every command against its own list of plants and safety limits, and a stop command never waits on a model.

None of that changes the v1 hardware, which is the point: the robot only ever sees MQTT messages, so each of these can be added later without touching it.

## Hardware

### Parts

<!--
Order log: fill in Cost as each order goes in, with what I actually paid.
Planned estimates from the shopping list (Dec 2026), for reference only:
  UGV02 chassis               149.99   confirm wheel encoders before ordering
  18650 cells (x3)             ~20     not included with the chassis
  RPLIDAR A1M8                 99.00   $103.12 at RobotShop incl. tariffs
  Raspberry Pi 5 4GB (robot)   ~110    after the Nov 2026 price rise (8GB is ~175)
  Active Cooler + 64GB microSD ~17
  12V -> 5V 5A buck converter  ~12
  M3 standoffs, 1020 nuts, top plate ~25
  Planned subtotal             ~433
Add rows for shipping and tax per order, like v0.
-->

| Part | Qty | Cost |
|---|---|---|
| Waveshare UGV02 chassis | 1 | |
| 18650 Li-ion cells | 3 | |
| RPLIDAR A1M8 | 1 | |
| Raspberry Pi 5 (4GB), robot | 1 | |
| Raspberry Pi 5 Active Cooler | 1 | |
| 64GB microSD card | 1 | |
| 12V to 5V 5A buck converter | 1 | |
| M3 standoff kit, 1020 boat nuts, top plate | 1 set | |
| Shipping | | |
| Sales tax | | |
| **Total** | | |

<!-- TODO: why each part (same style as v0): UGV02 payload/rails/3S UPS, A1M8 as the well-documented default, buck instead of a power bank. The LiDAR and 4 GB reasoning is in Design. -->

<!-- TODO: parts flat-lay photo -> /assets/images/v1-parts-flat-lay.jpg -->

## What's next

<!-- TODO -->

## References

1. {:#ref-1} "Raspberry Pi reveals further price rises," TechRadar, November 2026. <https://www.techradar.com/pro/we-want-to-make-sure-you-dont-pay-for-more-memory-than-you-need-raspberry-pi-reveals-further-price-rises-and-the-ram-shortage-is-once-again-to-blame>
2. {:#ref-2} "RoArm-M2-S Robotic Arm Control," Waveshare Wiki. <https://waveshare.com/wiki/RoArm-M2-S_Robotic_Arm_Control>

<!-- TODO: more references -->
