---
layout: page
title: About
permalink: /about/
---

**Rhizome** is a plant-care robot built in four versions:

* **v0, Sensing:** soil moisture sensors on ESP32 nodes report over MQTT to a
   Raspberry Pi 5 hub, with Home Assistant as the dashboard and phone alerts.
   My phone tells me when a plant is thirsty, and I'm the robot that waters it.
* **v1, Mobility:** a ROS2 rover (C++) with a LiDAR and its own Pi 5 that maps
   the room, reads the same MQTT topics through a bridge node, and drives to
   the plant that needs attention, then does a dry run of watering it with
   a pretend pump.
* **v2, Watering:** the real pump and reservoir carried on the rover, dosing in
   short pulses until the soil sensor says the plant has had enough.
* **v3, Manipulation:** an arm with a camera, so a vision model can line the
   nozzle up over any pot, including the ones on stands.

I'm building it to learn embedded, networking and robotics properly, and to
show the work, mistakes included.

TODO: a line or two about me, and contact links.
