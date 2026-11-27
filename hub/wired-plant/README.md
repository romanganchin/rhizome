# Wired test plant

The first Rhizome plant is wired straight to the Pi. A capacitive sensor feeds
an MCP3008 ADC, and a Python script publishes the reading to MQTT. It's a
stepping stone: later an ESP32 node publishes to the **same topics** and this
script is retired, without a gap in the plant's history in Home Assistant.

| File | What it does |
|---|---|
| [`calibrate.py`](calibrate.py) | Live raw readings from 1–8 channels side by side; capture dry/wet values |
| [`wired_plant.py`](wired_plant.py) | Reads one channel, publishes `moisture`, `moisture_raw`, status and HA discovery |
| [`config.example.yaml`](config.example.yaml) | Template for `config.yaml` (gitignored) |
| [`rhizome-wired-plant.service`](rhizome-wired-plant.service) | systemd unit that keeps the script running |

## Why the Pi needs an ADC

The sensor outputs an *analog* voltage (roughly 1.2–2.5 V depending on
moisture). The Pi's GPIO pins are *digital* only: they read high or low,
nothing in between. The MCP3008 is an analog-to-digital converter that turns
the voltage into a number from 0 to 1023 and sends it to the Pi over SPI, a
simple 4-wire serial bus (clock, data in, data out, chip select).

## Wiring

Everything runs at **3.3 V**. Never use the 5 V pins (2 and 4): the MCP3008's
output would then be 5 V and could damage the Pi's 3.3 V inputs.

| MCP3008 pin | Connects to |
|---|---|
| 16 VDD, 15 VREF | 3.3V (Pi pin 1) via the + rail |
| 14 AGND, 9 DGND | GND (Pi pin 6) via the − rail |
| 13 CLK | Pi pin 23 (GPIO11 SCLK) |
| 12 DOUT | Pi pin 21 (GPIO9 MISO) |
| 11 DIN | Pi pin 19 (GPIO10 MOSI) |
| 10 CS | Pi pin 24 (GPIO8 CE0) |
| 1 CH0 | Sensor AOUT |

Sensor VCC → + rail, sensor GND → − rail. Pin 1 of the chip is next to the
notch / dot. More sensors go on CH1–CH7 (pins 2–8).

## Setup on the Pi

```bash
# 1. Enable SPI (creates /dev/spidev0.0). 0 means "enable" in raspi-config's nonint mode.
sudo raspi-config nonint do_spi 0
ls /dev/spidev*                       # should list spidev0.0 and spidev0.1

# 2. GPIO libraries from apt. RPi.GPIO does NOT work on the Pi 5; gpiozero
#    with the lgpio backend does.
sudo apt install -y python3-gpiozero python3-lgpio python3-venv git

# 3. Get the repo
cd ~ && git clone https://github.com/<you>/rhizome.git    # TODO: real URL
cd ~/rhizome/hub/wired-plant

# 4. Virtual environment. --system-site-packages lets it see the apt-installed
#    gpiozero and lgpio, which aren't easy to pip-install on the Pi.
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python wired_plant.py --help
```

A *venv* is a private folder of Python packages for one project, so pip
installs don't touch the system Python that Raspberry Pi OS depends on.

## Calibrate

```bash
.venv/bin/python calibrate.py --channels 0-7
```

With up to eight sensors plugged into CH0–CH7, this tests them all at once.
For each sensor, hold it in the air for a few seconds (**dry**, the high
number), then stand it in a glass of water up to the line (**wet**, the low
number). Ctrl-C prints the min and max seen per channel. Each sensor is
slightly different, so record the values for each one.

## Configure and test

```bash
cp config.example.yaml config.yaml
vi config.yaml                          # plant id/name, channel, dry/wet values

read -s MQTT_PASS && export MQTT_PASS   # password into an env var, not the command line
.venv/bin/python wired_plant.py --once  # one reading, then exit
```

In another terminal, watch it arrive:

```bash
mosquitto_sub -h localhost -u rhizome -P "$MQTT_PASS" -t 'rhizome/#' -v
```

Run it without `--once` to publish every `interval_seconds` (Ctrl-C to stop;
the status topic goes to `offline`).

## Run it as a service

*systemd* starts the script at boot and restarts it if it crashes
(`Restart=always`). The service can't prompt for a password, so it reads it
from a small file outside the repo:

```bash
mkdir -p ~/.config/rhizome
( umask 077 && vi ~/.config/rhizome/mqtt.env )   # one line: MQTT_PASS=your-password
chmod 600 ~/.config/rhizome/mqtt.env            # only the rhizome user can read it
```

`umask 077` makes new files private from the moment they are created, and
`chmod 600` confirms it (owner read/write, nobody else).

```bash
sudo cp rhizome-wired-plant.service /etc/systemd/system/
sudo systemctl daemon-reload                       # re-read unit files
sudo systemctl enable --now rhizome-wired-plant    # start now and at every boot
journalctl -u rhizome-wired-plant -f               # follow the logs
```

The unit assumes the repo lives at `/home/rhizome/rhizome`; edit the paths if not.

## What it publishes

| Topic | Payload | Retained |
|---|---|---|
| `rhizome/plant/<plant_id>/moisture` | `41.5` | no |
| `rhizome/plant/<plant_id>/moisture_raw` | `612` | no |
| `rhizome/plant/<plant_id>/status` | `online` / `offline` | yes |
| `homeassistant/sensor/<plant_id>_moisture/config` | discovery JSON | yes |
| `homeassistant/sensor/<plant_id>_moisture_raw/config` | discovery JSON | yes |

The `offline` status is the MQTT *last will*: the broker publishes it on the
script's behalf if the connection drops without a goodbye (crash, power cut).

## Troubleshooting

- **Reads 0 or 1023 all the time:** check VREF and VDD are on 3.3 V, and that
  CLK/DOUT/DIN aren't swapped (DOUT goes to MISO, DIN to MOSI).
- **`PermissionError` on `/dev/spidev0.0`:** the user isn't in the `spi` group:
  `sudo usermod -aG spi,gpio rhizome`, then log in again.
- **Numbers jump around:** loose jumper, or the channel has no sensor (a
  floating input reads noise).
