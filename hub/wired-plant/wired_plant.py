#!/usr/bin/env python3
"""Publish soil moisture from one MCP3008 channel to MQTT.

The wired test plant for Rhizome Phase 1. Every interval it:
  1. reads the sensor several times and keeps the median (rejects spikes),
  2. converts the raw reading to a percentage using the calibration,
  3. publishes both to rhizome/plant/<plant_id>/moisture[_raw].

It also announces the plant to Home Assistant via MQTT discovery, and keeps
rhizome/plant/<plant_id>/status at "online"/"offline" (birth + last will),
so Home Assistant greys the sensor out if the script or the Pi dies.

An ESP32 node later takes over the same topics, so the history continues.
"""

import argparse
import json
import logging
import os
import signal
import statistics
import sys
import threading
import time
from pathlib import Path

import paho.mqtt.client as mqtt
import yaml

log = logging.getLogger("wired_plant")

DEFAULT_CONFIG = Path(__file__).resolve().parent / "config.yaml"
CONNECT_TIMEOUT_S = 10


# --------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------

def load_config(path):
    """Load the YAML config and resolve the MQTT password."""
    with open(path) as f:
        cfg = yaml.safe_load(f)

    mqtt_cfg = cfg["mqtt"]
    # Prefer an environment variable so the password never lives in the repo.
    env_name = mqtt_cfg.get("password_env")
    if env_name and os.environ.get(env_name):
        mqtt_cfg["password"] = os.environ[env_name]
    if not mqtt_cfg.get("password"):
        raise SystemExit(
            f"No MQTT password: set ${env_name or 'MQTT_PASS'} "
            "or mqtt.password in the config"
        )

    plant_id = cfg["plant"]["id"]
    if plant_id != plant_id.lower() or " " in plant_id or "_" in plant_id:
        raise SystemExit(f"plant.id must be lowercase-with-hyphens, got {plant_id!r}")
    if not 0 <= cfg["plant"]["channel"] <= 7:
        raise SystemExit("plant.channel must be 0-7")

    cfg.setdefault("interval_seconds", 300)
    cfg.setdefault("samples", 9)
    return cfg


# --------------------------------------------------------------------------
# Sensor
# --------------------------------------------------------------------------

def open_adc(channel):
    """Open one MCP3008 channel on SPI0 / CE0.

    Imported here rather than at the top so `--help` works on machines
    without gpiozero (like the Mac).
    """
    from gpiozero import MCP3008

    return MCP3008(channel=channel)


def read_raw(adc, samples):
    """Median of several raw readings (0-1023).

    The median ignores the occasional noisy reading, which a mean would not.
    """
    readings = []
    for _ in range(samples):
        readings.append(adc.raw_value)
        time.sleep(0.05)
    return int(statistics.median(readings))


def raw_to_percent(raw, dry, wet):
    """Linear map: dry -> 0 %, wet -> 100 %, clamped to 0-100.

    Capacitive sensors read *higher* when drier, so dry > wet, and the
    formula handles that without special cases.
    """
    percent = (raw - dry) / (wet - dry) * 100.0
    return round(min(100.0, max(0.0, percent)), 1)


# --------------------------------------------------------------------------
# MQTT
# --------------------------------------------------------------------------

def topics(plant_id):
    base = f"rhizome/plant/{plant_id}"
    return {
        "moisture": f"{base}/moisture",
        "raw": f"{base}/moisture_raw",
        "status": f"{base}/status",
    }


def discovery_messages(cfg):
    """Home Assistant MQTT discovery configs, as (topic, payload) pairs.

    The ESPHome node publishes identical configs (same unique_id), so Home
    Assistant treats it as the same entity and the history is unbroken.
    """
    plant_id = cfg["plant"]["id"]
    t = topics(plant_id)
    device = {
        "identifiers": [f"rhizome_{plant_id}"],
        "name": cfg["plant"]["name"],
        "manufacturer": "Rhizome",
        "model": "Plant moisture sensor",
    }
    common = {
        "availability_topic": t["status"],
        "payload_available": "online",
        "payload_not_available": "offline",
        "state_class": "measurement",
        "device": device,
    }
    moisture = {
        **common,
        "name": "Moisture",
        "unique_id": f"rhizome_{plant_id}_moisture",
        "state_topic": t["moisture"],
        "unit_of_measurement": "%",
        "device_class": "moisture",
    }
    raw = {
        **common,
        "name": "Moisture raw",
        "unique_id": f"rhizome_{plant_id}_moisture_raw",
        "state_topic": t["raw"],
        "entity_category": "diagnostic",
        "icon": "mdi:sine-wave",
    }
    prefix = "homeassistant/sensor"
    return [
        (f"{prefix}/{plant_id}_moisture/config", json.dumps(moisture)),
        (f"{prefix}/{plant_id}_moisture_raw/config", json.dumps(raw)),
    ]


def make_client(cfg, connected, once):
    m = cfg["mqtt"]
    plant_id = cfg["plant"]["id"]
    t = topics(plant_id)

    # A one-shot run uses its own client id: the broker kicks off an existing
    # session with the same id, which would disconnect the running service.
    client_id = f"rhizome-wired-{plant_id}" + ("-once" if once else "")
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
    client.username_pw_set(m["username"], m["password"])

    if not once:
        # Last will: the broker publishes this for us if we vanish without
        # disconnecting cleanly (crash, power cut, network loss).
        client.will_set(t["status"], "offline", qos=1, retain=True)

    # paho retries automatically while loop_start() runs; back off up to 60 s.
    client.reconnect_delay_set(min_delay=1, max_delay=60)

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            log.error("MQTT connect failed: %s", reason_code)
            return
        log.info("Connected to %s:%s", m["host"], m["port"])
        # Re-sent on every (re)connect: cheap, and repairs a broker restart.
        for topic, payload in discovery_messages(cfg):
            client.publish(topic, payload, qos=1, retain=True)
        if not once:
            client.publish(t["status"], "online", qos=1, retain=True)
        connected.set()

    def on_disconnect(client, userdata, flags, reason_code, properties):
        connected.clear()
        if reason_code != 0:
            log.warning("Disconnected (%s); will retry", reason_code)

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    return client


def publish_reading(client, cfg, adc):
    plant_id = cfg["plant"]["id"]
    cal = cfg["calibration"]
    t = topics(plant_id)

    raw = read_raw(adc, cfg["samples"])
    percent = raw_to_percent(raw, cal["dry"], cal["wet"])

    infos = [
        client.publish(t["moisture"], str(percent), qos=1),
        client.publish(t["raw"], str(raw), qos=1),
    ]
    log.info("%s: %.1f %% (raw %d)", plant_id, percent, raw)
    return infos


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="Publish soil moisture from an MCP3008 channel to MQTT.",
    )
    p.add_argument(
        "--config", type=Path, default=DEFAULT_CONFIG,
        help=f"path to the YAML config (default: {DEFAULT_CONFIG.name} next to this script)",
    )
    p.add_argument(
        "--once", action="store_true",
        help="publish a single reading and exit (handy for testing)",
    )
    p.add_argument("-v", "--verbose", action="store_true", help="debug logging")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        stream=sys.stdout,
    )

    cfg = load_config(args.config)
    adc = open_adc(cfg["plant"]["channel"])

    connected = threading.Event()
    stop = threading.Event()
    client = make_client(cfg, connected, args.once)

    # systemd stops services with SIGTERM; treat it like Ctrl-C.
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())

    m = cfg["mqtt"]
    # connect_async + loop_start: the network runs in a background thread
    # that also handles reconnects, so the main loop only has to read & publish.
    client.connect_async(m["host"], m["port"], keepalive=60)
    client.loop_start()

    try:
        if args.once:
            if not connected.wait(CONNECT_TIMEOUT_S):
                log.error("Could not connect to %s:%s", m["host"], m["port"])
                return 1
            for info in publish_reading(client, cfg, adc):
                info.wait_for_publish(timeout=5)
            return 0

        while not stop.is_set():
            if connected.is_set():
                publish_reading(client, cfg, adc)
            else:
                log.warning("Not connected; skipping this reading")
            # Sleeps for the interval, but wakes immediately on SIGTERM.
            stop.wait(cfg["interval_seconds"])

        log.info("Stopping")
        # A clean disconnect doesn't trigger the last will, so say goodbye.
        if connected.is_set():
            client.publish(topics(cfg["plant"]["id"])["status"],
                           "offline", qos=1, retain=True).wait_for_publish(timeout=5)
        return 0
    finally:
        client.disconnect()
        client.loop_stop()
        adc.close()


if __name__ == "__main__":
    sys.exit(main())
