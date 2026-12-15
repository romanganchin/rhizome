---
layout: post
title: "v0, part 1: My plants need a robot (apparently)"
series: v0
part: 1
description: "Why I want a robot to water my plants, what already exists, and how I designed v0: soil sensors that report to a hub."
tags: [design, raspberry-pi, mqtt]
---

{% include reading-time.html %}

**Table of contents**
* TOC
{:toc}

## Background

<a id="ai-3"></a>It's almost 2027. Robots vacuum floors and AI writes emails. You'd think someone would have built a robot that waters houseplants. From what I could find, not really. There are a few close solutions:

* <a id="ai-1"></a><span class="ai" title="Drafted by AI, edited by me" style="text-decoration: underline dotted #999; text-underline-offset: 3px;">**Irrigation timers** run [drip lines](https://en.wikipedia.org/wiki/Drip_irrigation) on a fixed schedule. They don't check the plant or the soil [[1]](#ref-1).</span>
* <span class="ai" title="Drafted by AI, edited by me" style="text-decoration: underline dotted #999; text-underline-offset: 3px;">**Self-watering pots** keep a reservoir under the plant, and the soil wicks water up from it [[2]](#ref-2). No electronics, but every pot needs its own reservoir, and you still have to refill it.</span>
* <span class="ai" title="Drafted by AI, edited by me" style="text-decoration: underline dotted #999; text-underline-offset: 3px;">**Plant sensors** like Xiaomi's Flower Care send moisture, light, temperature and fertility readings to a phone app [[3]](#ref-3). They tell you; they don't water.</span>
* <span class="ai" title="Drafted by AI, edited by me" style="text-decoration: underline dotted #999; text-underline-offset: 3px;">**FarmBot** is an open-source [gantry robot](https://en.wikipedia.org/wiki/Cartesian_coordinate_robot) that plants, waters and weeds a raised garden bed [[4]](#ref-4), and it can use a soil sensor to decide how much to water [[5]](#ref-5). It's built around one fixed bed, not pots spread around a room.</span><sup style="font-size:0.7em;color:#828282;">[AI]</sup>

To summarize, the "robotic/automated" solutions tend to either run tubing all over the place, which assumes a controlled environment, or water many plants that sit close together. FarmBot even plants the seeds with a robot, which is super cool.

## Motivation

I have some plants, and I didn't even buy any of them. I'm not sure how this happened:

![The six plants Rhizome looks after: hoya, monstera, dracaena, pothos, aloe and ponytail palm]({{ "/assets/images/plant-lineup.jpg" | relative_url }})

Unfortunately, my plants aren't all in one place. And from an aesthetic point of view, would I really want all my plants in one corner with a bunch of wires? Wouldn't it be cool to have a little assistant that drives around and waters the plants when they need it?

![Concept sketch of the finished Rhizome: a wheeled robot with a water tank and an arm follows dotted routes to three potted plants and waters them, while each pot's soil sensor and the robot talk to a home base]({{ "/assets/diagrams/rhizome-concept.png" | relative_url }})

Watering plants is error-prone. Life gets busy, and sometimes I water them a lot and sometimes not enough. Does anyone even know how much water and light each kind of plant needs, if you aren't a botanist and don't research plants before buying them? I also wanted a fun project where I'd get to learn some stuff. So, like any normal person, I decided to automate the task with a robot. That seemed like something that should be pretty easy...

<figure style="text-align: center;">
  <a href="https://xkcd.com/1319/"><img src="https://imgs.xkcd.com/comics/automation.png" alt="xkcd 1319, Automation: a graph where the time spent automating a task keeps growing and never pays off" title="'Automating' comes from the roots 'auto-' meaning 'self-', and 'mating', meaning 'screwing'."></a>
  <figcaption><em>xkcd 1319, "Automation" <a href="#ref-6">[6]</a>.</em></figcaption>
</figure>

## The plan

I only had a few requirements:

1. Don't change the environment to help the plant watering system.
2. Water the plants when they need water.
3. Focus on what adds the most value for learning new things.

For v0, I decided to design something super simple that met all the requirements and would be a building block for future versions.

*Think big, start small.*

v0 is a plant sensor system that will tell the future robot what needs water. When a plant gets dry, my phone gets a notification, and for now, I'm the robot that waters it. I know this isn't an assistant that drives itself, but I have to start somewhere.

## Design

At first, I thought wiring the sensors to a Raspberry Pi would be the simplest way to collect readings. Something like this:

![My first plan: three sensors wired to an MCP3008 on a Raspberry Pi, a Python script saving readings to SQLite, and a hand-built dashboard]({{ "/assets/diagrams/sensing-overview.png" | relative_url }})

After some brainstorming, I realized that would limit my solution to one fixed spot in my apartment; exactly what I was trying to avoid! At that point, I might as well just build an irrigation system and not bother with any of this, and what fun would that be?

There was another issue. If my goal was to build a robot, how much would I really learn from building a FastAPI and SQLite dashboard on the Pi? I decided to stay focused on the end-to-end system and the robot, which meant using Home Assistant [[7]](#ref-7) instead of building my own monitoring software.

In the end, I landed on a simple design: many [edge](https://en.wikipedia.org/wiki/Edge_computing) sensors publishing to one hub, a layout canonically called [hub-and-spoke](https://en.wikipedia.org/wiki/Star_network). The hub runs the [message broker](https://en.wikipedia.org/wiki/Message_broker) for a [pub/sub](https://en.wikipedia.org/wiki/Publish%E2%80%93subscribe_pattern) design. <a id="ai-4"></a>The sensors and everything that uses their readings are [decoupled](https://en.wikipedia.org/wiki/Loose_coupling): they only talk through the broker, so I can add the robot later without touching the sensors. It also means the plants can stay wherever they are.

![v0 architecture: sensor nodes in each pot publish over Wi-Fi and MQTT to the Mosquitto broker on a Raspberry Pi 5; Home Assistant subscribes and sends phone alerts, and the robot will subscribe later]({{ "/assets/diagrams/v0-architecture.png" | relative_url }})

That left one last decision as I picked parts: if I wasn't going to keep the wired setup, was it even worth building? I decided it was. From my experience with distributed systems, when there are many parts, things tend to break. I wanted to go step by step, from the bottom up, so I could check that each component worked before moving on to the next one.

I had no idea how reliable the sensors would be or how hard anything would be to set up. So I decided to test the sensors with a wired connection first, instead of going wireless in one go. That way, if anything went wrong, I could catch it early.

## Hardware

### Parts

| Part | Qty | Cost |
|---|---|---|
| Raspberry Pi 5 (4GB) | 1 | $110.00 |
| Raspberry Pi 5 case (with fan) | 1 | $10.95 |
| Raspberry Pi 27W USB-C power supply | 1 | $12.95 |
| SanDisk Ultra 64GB microSD card | 1 | $24.99 |
| ELEGOO ESP32 dev boards (ESP-WROOM-32, USB-C) | 3 | $19.99 |
| AITRIP capacitive soil moisture sensors v1.2 | 10 | $11.99 |
| MCP3008-I/P 8-channel 10-bit ADC | 2 | $14.49 |
| Breadboard and jumper wire kit | 1 | $9.99 |
| Shipping (Pi, case and power supply) | | $18.95 |
| Sales tax (everything else) | | $5.09 |
| **Total** | | **$239.39** |

### Analysis

I had a rough list of parts, but I still didn't know whether it mattered if I bought the most expensive Pi 5 or a cheaper one. To decide, I worked backwards from my design.

I knew this Raspberry Pi would be the hub of the project. That meant it needed to:

1. Run the broker.
2. Store the messages.
3. Run Home Assistant.

In a future version, I might also want to take pictures of the plants, but I didn't know how big those photos would be, so I wanted some spare storage on the hub.

I started with the clear requirements. Home Assistant lists them on its website: at least 2 GB of RAM and a 32 GB SD card on a Pi [[8]](#ref-8). The 4 GB model was only about $30 more than the 2 GB, and since I might want to use the hub for other projects later, I went with the bigger one.

Next, I double-checked that Home Assistant would have room for the readings, since the broker is pass-through and doesn't store anything long term. I have 6 plants, and each one sends 2 messages every 5 minutes. That comes to roughly:

12 messages every 5 minutes, or 144 an hour. ~140 × ~25 (for 24 hours) = 14,000 ÷ 4 = **~3,500 messages a day**.

Each message carries one topic of about 30 bytes (`rhizome/plant/monstera/moisture` is 31 characters, and each character is one byte), plus header overhead from the protocol [[9]](#ref-9), so roughly 40 bytes. TCP/IP and Wi-Fi headers bring that to about 100 bytes on the wire. At 3,500 messages a day, that's 10² × 3.5 × 10³ = 3.5 × 10⁵ bytes, or **about 350 KB a day**. Over a year, that's ~400 KB × ~400 days ≈ 1.6 × 10⁵ KB, or **about 160 MB**.

<a id="ai-2"></a><span class="ai" title="Drafted by AI, edited by me" style="text-decoration: underline dotted #999; text-underline-offset: 3px;">Home Assistant stores each reading with some extra overhead, but it only keeps 10 days of detailed history by default [[10]](#ref-10), so on disk it stays around 10 MB. Even if it kept everything, a small SD card would take decades to fill with readings. It also means I can read much more often later, like while the robot is watering, without worrying about space.</span><sup style="font-size:0.7em;color:#828282;">[AI]</sup>

With the minimum requirements out of the way, the other deciding factors were popularity (I wanted what I bought to work and have good documentation) and, finally, cost.

<a id="ai-5"></a>The Raspberry Pi and the classic ESP32 have years of documentation, tutorials and forum answers behind them, which matters a lot when something doesn't work and I'm the only one debugging it.

<a id="ai-6"></a>A 64 GB card was only $2.60 more than a 32 GB one ($24.99 vs. $22.39), so doubling the storage was an easy decision. For RAM, 4 GB struck the right balance between price and need, and it still leaves room for the broker, Docker and other side projects.

For the sensor nodes, I picked the classic ESP32 (ESP-WROOM-32) boards. ESPHome supports them out of the box, and they work over Wi-Fi and connect directly to the moisture sensors.

For the sensors, I picked [capacitive ones](https://rbaron.net/blog/2021/04/05/How-capacitive-soil-moisture-sensors-work) over the resistive kind. They were still fairly cheap, and they should last longer.

The MCP3008s and the breadboard kit were only for testing the wired setup, and they were cheap enough that the exact choice didn't matter much. <a id="ai-7"></a>The one interesting part is why the MCP3008 is needed at all: the sensor puts out an analog voltage, and the Pi has no built-in way to read one, so this chip converts the reading into a number the Pi can use.

![Everything for the hub, still in the boxes: Pi 5, case, 27 W power supply, microSD card, ESP32 boards, MCP3008s, sensors and a breadboard kit]({{ "/assets/images/parts-flat-lay.jpg" | relative_url }})

## Where things stand

Well, I have a design and some parts, but nothing actually exists yet :). In the next part, I'll talk about the wired setup.

<a id="ai-8"></a>One limitation: these sensors still need wall power, but that makes prototyping easier. In the future, it'd be cool to follow [b-parasite](https://github.com/rbaron/b-parasite) [[11]](#ref-11) and make wireless sensors that run for a long time on battery power.

## References

1. {:#ref-1} W. B. Smith, "Landscape Irrigation Equipment Part 6: Timers & Controllers," Clemson Cooperative Extension, Home & Garden Information Center. <https://hgic.clemson.edu/factsheet/landscape-irrigation-equipment-part-6-timers-controllers/>
2. {:#ref-2} S. Higgins, "Self-Watering Wicking Container" (AEN-157), University of Kentucky Cooperative Extension, revised April 2024. <https://publications.ca.uky.edu/files/AEN157.pdf>
3. {:#ref-3} "Flower Care," app listing, Apple App Store. <https://apps.apple.com/app/flower-care/id1095274672>
4. {:#ref-4} "FarmBot," FAO Agritech Observatory. <https://agritechobservatory.review.fao.org/en/farmbot>
5. {:#ref-5} "FarmBot: Robotics, Analytics, and Sustainability," UConn Innovate Labs, March 2021. <https://innovatelabs.business.uconn.edu/2021/03/24/farmbot-robotics-analytics-and-sustainability>
6. {:#ref-6} R. Munroe, "Automation," xkcd #1319, licensed CC BY-NC 2.5. <https://xkcd.com/1319/>
7. {:#ref-7} "Home Assistant," Open Home Foundation. <https://www.home-assistant.io/>
8. {:#ref-8} "How Home Assistant runs," Home Assistant documentation. <https://www.home-assistant.io/installation/how-home-assistant-runs/>
9. {:#ref-9} A. Banks and R. Gupta (eds.), "MQTT Version 3.1.1," OASIS Standard, 29 October 2014. <https://docs.oasis-open.org/mqtt/mqtt/v3.1.1/os/mqtt-v3.1.1-os.html>
10. {:#ref-10} "Recorder," Home Assistant documentation (purge_keep_days). <https://www.home-assistant.io/integrations/recorder/>
11. {:#ref-11} rbaron, "b-parasite: an open source DIY soil moisture sensor," GitHub. <https://github.com/rbaron/b-parasite>

## AI usage

{% include ai-note.html %}

**Drafted by AI** (underlined in the post):

* [Background: the four existing solutions](#ai-1)
* [Analysis: how Home Assistant stores the readings](#ai-2)

**Reworded by AI** (my ideas, AI's wording):

* [Background: "It's almost 2027. Robots vacuum floors…"](#ai-3)
* [Design: "The sensors and everything that uses their readings are decoupled…"](#ai-4)
* [Analysis: "The Raspberry Pi and the classic ESP32 have years of documentation…"](#ai-5)
* [Analysis: "A 64 GB card was only $2.60 more than a 32 GB one…"](#ai-6)
* [Analysis: "The one interesting part is why the MCP3008 is needed at all…"](#ai-7)
* [Where things stand: "One limitation: these sensors still need wall power…"](#ai-8)
