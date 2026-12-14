# Mosquitto: the MQTT broker

Mosquitto is the message hub at the centre of Rhizome. Every sensor publishes
to it, and Home Assistant (and later the robot) subscribes to it. It runs
directly on the Pi as a normal system service, not in Docker. It's tiny, and
native install means `systemctl` and `journalctl` work the usual way.

> **MQTT in one paragraph:** clients connect to a *broker* and either
> *publish* a message to a *topic* (a path like `rhizome/plant/monstera/moisture`)
> or *subscribe* to topics, with `+` (one level) and `#` (everything below)
> as wildcards. Publishers and subscribers never talk to each other directly,
> so you can add a dashboard or a robot later without touching the sensors.

## 1. Install

On the Pi:

```bash
sudo apt update
sudo apt install -y mosquitto mosquitto-clients
```

`mosquitto` is the broker; `mosquitto-clients` gives you `mosquitto_pub` and
`mosquitto_sub` for testing. You'll want the clients on the Mac too:
`brew install mosquitto`.

## 2. Install the config

From a checkout of this repo on the Pi:

```bash
sudo cp hub/mosquitto/rhizome.conf /etc/mosquitto/conf.d/rhizome.conf
```

See [`rhizome.conf`](rhizome.conf) for what each line does. The short version
is: listen on port 1883 on the LAN, and require a username and password.

## 3. Create the password file

```bash
sudo mosquitto_passwd -c /etc/mosquitto/passwd rhizome
```

It prompts for the password twice, so it never lands in your shell history.
`-c` **creates** the file and overwrites any existing one. Leave `-c` off when
adding more users later, or you'll wipe the first one.

Then lock the file down:

```bash
sudo chown mosquitto:mosquitto /etc/mosquitto/passwd
sudo chmod 640 /etc/mosquitto/passwd
```

Why: Linux file permissions are three groups of read/write/execute bits:
**owner**, **group** and **everyone else**. `640` means the owner can read and
write (6), the group can read (4), and everyone else gets nothing (0). The
broker runs as the `mosquitto` user, so making it the owner lets it read the
file, and other users on the Pi can't read even the hashes. Recent Mosquitto
versions warn at startup if the file is world-readable, and future versions
plan to refuse to start.

## 4. Restart and check

```bash
sudo systemctl restart mosquitto
sudo systemctl status mosquitto        # look for "active (running)"
sudo journalctl -u mosquitto -n 20     # recent log lines if it didn't start
```

`systemctl` controls *systemd*, the program that starts and supervises
services on most Linux systems. Mosquitto is enabled at boot by default.

## 5. Test

Never type the password inline: it would end up in your shell history and be
visible to other users in `ps`. Read it into an environment variable once per
terminal instead (`-s` hides the typing):

```bash
read -s MQTT_PASS && export MQTT_PASS
```

**Terminal 1** (subscribe to everything Rhizome publishes, `-v` prints the topic too):

```bash
mosquitto_sub -h localhost -u rhizome -P "$MQTT_PASS" -t 'rhizome/#' -v
```

**Terminal 2** (publish a fake reading):

```bash
mosquitto_pub -h localhost -u rhizome -P "$MQTT_PASS" -t 'rhizome/plant/test/moisture' -m 42
```

Terminal 1 should print `rhizome/plant/test/moisture 42`.

Then repeat both from the Mac with `-h 192.168.1.50` (or `-h rhizome-hub.local`)
to prove the broker is reachable over the network, not just from the Pi itself.

![mosquitto_pub and mosquitto_sub working](../../docs/assets/images/pub_sub_works.png)

## Gotchas

- **macOS Local Network permission.** Since macOS Sequoia, apps need
  permission to talk to devices on your LAN (System Settings → Privacy &
  Security → Local Network). If an app isn't allowed, connections to
  `192.168.1.50` fail with errors like `No route to host` even though the Pi is
  up. Terminal works once allowed. In this project the code editor is
  *deliberately* left blocked, so anything that touches the Pi or the broker
  is run from Terminal.
- **Mosquitto 2.x is localhost-only by default.** Without `listener 1883`,
  connections from the Mac or the ESP32s are refused while local tests work.
- **`Connection Refused: not authorised`** means a wrong username or password,
  or that the password file isn't readable by the `mosquitto` user (see step 3).
- Changed the config or the password file? Restart Mosquitto again.
