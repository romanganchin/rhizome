---
layout: page
title: About
permalink: /about/
---

**Rhizome** is a plant-care robot built in four stages:

1. **Sensing:** soil moisture sensors report over MQTT to a Raspberry Pi 5
   hub, with Home Assistant as the dashboard and alerts.
2. **Mobility:** a ROS2 rover (C++) that reads the same MQTT topics through a
   bridge node and drives to the plant that needs attention.
3. **Watering:** a pump and reservoir on the rover.
4. **Manipulation:** a small arm for the jobs a hose can't do.

I'm building it to learn embedded, networking and robotics properly, and to
show the work, mistakes included.

TODO: a line or two about me, and contact links.
