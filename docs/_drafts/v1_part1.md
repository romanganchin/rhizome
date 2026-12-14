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

<!-- TODO: chassis choice (UGV02 vs. UGV Rover / M2 / DIY / Yahboom), second Pi on the robot so the hub stays put, LiDAR on a top plate, everything off the 3S pack. -->

## Hardware

### Parts

<!--
Order log: fill in Cost as each order goes in, with what I actually paid.
Planned estimates from the shopping list (Dec 2026), for reference only:
  UGV02 chassis               149.99   confirm wheel encoders before ordering
  18650 cells (x3)             ~20     not included with the chassis
  RPLIDAR A1M8                 99.00   $103.12 at RobotShop incl. tariffs
  Raspberry Pi 5 4GB (robot)   ~85     Oct 2026 MSRP, check current price
  Active Cooler + 64GB microSD ~17
  12V -> 5V 5A buck converter  ~12
  M3 standoffs, 1020 nuts, top plate ~25
  Planned subtotal             ~408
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

<!-- TODO: why each part (same style as v0): UGV02 payload/rails/3S UPS, A1M8 as the well-documented default, 4GB Pi is enough for headless Nav2 + slam_toolbox, buck instead of a power bank. -->

<!-- TODO: parts flat-lay photo -> /assets/images/v1-parts-flat-lay.jpg -->

## What's next

<!-- TODO -->

## References

<!-- TODO -->
