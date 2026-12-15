# Networking: PC ↔ robot

How the PC reaches the robot (SSH, VNC, ROS) on each network, and what was measured.
Moved out of `dev-env.md` on 2026-12-02. Passwords are not stored here.

## Quick reference

| Setup | Robot IP | SSH | Remmina (VNC) | ROS link (container) |
|---|---|---|---|---|
| **Travel router** (demos, field; default since 2026-12-02) | `192.168.8.121` | `a1-router` | *A1 travel router (VNC)* | `source /ws/robot/robot-link.sh` |
| Home Wi-Fi | `192.168.4.46` | `a1` | *A1 robot (VNC)* | same |
| Robot hotspot (`ROSMASTER-A1`) | `192.168.1.11` | `a1-hot` (or `a1` when `a1-hotspot` is up) | *A1 independent networking (VNC)* | same (picks the dongle) |
| Ethernet cable PC ↔ robot | `10.42.0.232` | `a1-eth` | *A1 Ethernet (VNC)* | (not tested for ROS) |

- Use **host** terminals for SSH/git and **container** terminals for ROS.
- `robot-link.sh` picks the PC interface for ROS by itself (see *ROS link*). To force one:
  `A1_DDS_IFACE=<iface> source /ws/robot/robot-link.sh`.
- Robot Wi-Fi profiles in priority order (NetworkManager, robot side):

  | Profile | SSID | Priority |
  |---|---|---|
  | `travel-router-5G` | `travel-router-5G` | 40 |
  | `travel-router-2G` | `travel-router` (2.4 GHz) | 25 |
  | `home-wifi-5G` | home, 5 GHz only | 20 |
  | `home-wifi` | home, any band | 10 |
  | `Hotspot` | robot hosts `ROSMASTER-A1` | −10 |

  **NetworkManager only chooses when it connects.** It does not leave a working network
  for a higher-priority one that appears later. Example (2026-12-02): the router rebooted
  for a firmware update, the robot fell back to home Wi-Fi and stayed there. Switch by hand:
  `ssh a1 'sudo nmcli con up travel-router-5G'` (the session drops; reconnect with `a1-router`),
  or reboot the robot. Away from home this doesn't happen (no home Wi-Fi to fall back to).

## Travel router (GL.iNet GL-MT3000, since 2026-12-02)
- Replaces the PC dongle + robot hotspot for demos and field tests. The robot is an ordinary
  Wi-Fi client, so CycloneDDS needs nothing special.
- LAN `192.168.8.0/24`, router at `192.168.8.1` (admin page there). Robot address reserved in
  the router (Clients → reserve IP; appeared after the 2026-12-02 firmware update):
  `192.168.8.121`, MAC `<robot Wi-Fi MAC>` (robot `wlP1p1s0`).
- PC: **cable to the router in the field** (laptop port `enp130s0`, gets `192.168.8.x` by DHCP).
  Router Wi-Fi works too (`travel-router-5G`).
- **Uplink: repeater mode** onto home Wi-Fi gives the router (and robot) internet; the router
  keeps its own network for the robot. Useful for NTP (robot clock) and `git pull`. In the
  field it runs without an uplink: everything local still works (tested before the repeater
  was on). Don't point the repeater at SCU-Guest (captive portal).
  - Without internet the robot clock is not NTP-synced: check `timedatectl` before recording
    bags and set it from the PC if needed.
  - In repeater mode the router's 5 GHz network follows the uplink's channel (home: ch 36).
    On its own it picked **ch 52, a DFS channel** (radar listen at start-up, may switch away
    when radar is detected). If that matters in the field, set a fixed non-DFS channel
    (36–48 or 149–161) in the admin page.
- Measured 2026-12-02 (robot on 5 GHz, −25 dBm, 867 Mbit/s link):

  | PC link | Ping | Robot → PC | ROS from the PC |
  |---|---|---|---|
  | Cable to router | 0% loss, 2.3 ms avg | 60 MB/s (58 with repeater on) | 31 topics; `/scan` 10.0, `/odom` 30.0, camera info / RGB / depth 24.8 / 24.5 / 24.8 Hz; 3 image subscribers at once all ~24.5 Hz |
  | Router Wi-Fi | 0% loss | — | 31 topics; `/scan` 10.0, `/odom` 29.8, raw RGB 20.9 Hz |

  Far better than the dongle on the robot hotspot (3.4 MB/s) or home Wi-Fi, where raw RGB
  didn't get through at all.

## Home Wi-Fi
- Robot at `192.168.4.46`, reserved in the home router (robot Wi-Fi MAC). Profiles have
  `powersave 2` (off).
- **Band preference (2026-11-20):** `home-wifi-5G` (band `a`, priority 20) first,
  `home-wifi` (any band, priority 10) as fallback. Check the band with
  `iw dev wlP1p1s0 link` (freq 5xxx = 5 GHz).
- Measured 2026-11-20 (robot away from the router), over SSH:

  | Band | Robot→PC | PC→robot | Ping avg/max |
  |---|---|---|---|
  | 2.4 GHz | 4.4 MB/s | 1.0 MB/s | 8.7 / 24 ms |
  | 5 GHz | 9.4 MB/s | 11.6 MB/s | 5.1 / 16 ms |

  Enough for scan/TF/map + compressed images. Raw RGB (~23 MB/s) gave no rate on the PC
  (2026-12-02, `camera_info` 24 Hz): use compressed or throttled images for live viewing here.
- Latency: robot → router ~2 ms. The PC's Wi-Fi (Realtek RTL8852CE, `rtw89`) spikes to
  ~170 ms even with NM powersave off; probably driver power saving/ASPM (fix needs module
  options + reboot). Deferred: only affects live viewing.

## Ethernet cable PC ↔ robot
- `a1-eth` → `10.42.0.232`. PC profile `robot-direct` (`ipv4.method shared`; the PC runs DHCP
  on the link), tied to the USB-C Ethernet adapter. Fallback when Wi-Fi is down, and the fast
  way to copy bags (`ROBOT=a1-eth scripts/robot-sync.sh bags`).
- **Laptop's built-in port (`enp130s0`, 2026-12-02):** `robot-direct` doesn't apply, and the
  automatic "Wired connection 1" waits for a DHCP server that isn't there, dropping the link
  every ~45 s. Temporary profile (memory only, gone after reboot):
  `nmcli con add type ethernet ifname enp130s0 con-name robot-direct-tmp ipv4.method shared ipv6.method link-local connection.autoconnect no save no && nmcli con up robot-direct-tmp`.
  With no setup at all, IPv6 link-local works: `ping -6 ff02::1%enp130s0` lists the robot's
  `fe80::` address, then `ssh -o HostKeyAlias=a1-robot jetson@fe80::…%enp130s0`.
  (On the travel router, the same port just takes DHCP from the router.)
- **Unplug the cable when using Wi-Fi**: with both up, the robot's CycloneDDS may pick the
  cable and the PC the Wi-Fi, and the PC sees no robot topics (2026-12-02).

## Robot hotspot ("independent networking") and the university
- NM profile `Hotspot`, SSID `ROSMASTER-A1`, robot at `192.168.1.11`
  (`ipv4.method shared`, DHCP .20–.254). Priority −10: only when no known network is around.
  Force it: `sudo nmcli con up Hotspot`. (Was 30 on 2026-12-01 for the university sessions.)
- **5 GHz, channel 36** since 2026-12-01 (was automatic, which picked 2.4 GHz ch 1). Ch 36 is one
  of the few 5 GHz channels the Jetson card may transmit on as an AP (`iw list`: 44/153/157 are
  "no IR"; regulatory domain unset, `00`). Undo:
  `sudo nmcli con mod Hotspot 802-11-wireless.band "" 802-11-wireless.channel 0`.
- **Needs `AllowMulticast spdp`** (now always on; see *ROS link*), or the camera drops to ~3 Hz.
- **University (2026-12-01): SCU-Guest can't carry the robot link.** With PC and robot both
  signed on to its portal, ping and SSH fail both ways (client isolation). Workaround used:
  **USB Wi-Fi dongle on the PC** (Netgear WNDA4100, `rt2800usb`, `wlx<MAC>`), PC profile
  `a1-hotspot` tied to it (`never-default`), built-in Wi-Fi stays on SCU-Guest for internet.
  5 GHz: 0% ping loss, ~20 ms, 3.4 MB/s; 2.4 GHz ch 1: 50–80% loss. The travel router replaces this.

## SSH and remote desktop
- Key auth with the PC's `~/.ssh/id_ed25519` (on the host, not the container). All aliases use
  `HostKeyAlias a1-robot` (ED25519 `<robot host key>`), so one
  host key covers every address. Aliases: see *Quick reference*.
- Setting a Wi-Fi password over SSH: `sudo nmcli --ask` fails ("no secrets"); use
  `read -rsp` + `nmcli con mod <name> wifi-sec.psk "$p"` + `nmcli con up <name>`.
- Remote desktop: gnome-remote-desktop, VNC on 5900, same password as the login. Remmina has one
  profile per setup (*Quick reference*), files in `~/.local/share/remmina/`. **One VNC session
  at a time**; a stale one gives "server closed connection" (robot log: "Refusing new VNC
  connection: already an active session"; happened 2026-12-02 after the robot changed networks
  mid-session). Two places can hold the old session:
  - **Remmina on the PC** still has a connection open (hidden tab/window, or a window that closed
    but left the connection up). Check: `ss -tnp | grep :5900` on the PC. Fix: quit Remmina
    completely and reopen (worked 2026-12-02).
  - **The robot** keeps a session whose client is gone (no connection in
    `ss -tn state established "( sport = :5900 )"` on the robot). Fix: reboot the robot
    (restarting `gnome-remote-desktop` over SSH hung on 2026-12-02).
- Editing on the robot: VS Code Remote-SSH → "Connect to Host…" → the alias. Close it while
  recording (Jetson RAM/CPU).

## ROS link (CycloneDDS)
- Robot: domain 62 + CycloneDDS (Yahboom's `~/.bashrc`). Container:
  `source /ws/robot/robot-link.sh` joins the robot's graph (`--net=host`). Bag replays stay on
  domain 77, localhost only (fresh shell). Run RViz on the PC during Nav2 runs: with RViz on the
  Jetson (VNC), `/odom` dropped to 10 Hz and the controller to 13 of 20 Hz.
- **Interface choice.** CycloneDDS uses one interface. With two networks up it can pick the wrong
  one and see only `/parameter_events` and `/rosout`. `robot-link.sh` picks, in order:
  1. `A1_DDS_IFACE`, if set;
  2. the interface with a route to the travel router's `192.168.8.0/24` (cable wins over Wi-Fi);
  3. the USB dongle, if up (robot-hotspot setup);
  4. the interface with the laptop's default route (home network, by dock cable or Wi-Fi), unless
     the robot-direct cable (`10.42.0.0/24`) is up. Added 2026-12-10: with only the dock cable
     connected, CycloneDDS left to itself saw 2 nodes; pinned to the dock, 38;
  5. none: CycloneDDS chooses.
- **`AllowMulticast spdp` (applied 2026-12-02, robot and PC).** Multicast carries discovery
  only; all data goes unicast.
  - Why: Cyclone 0.10.5's default multicasts data to topics with ≥ 2 readers, **except on
    interfaces it detects as Wi-Fi**. Its trace (`Tracing/Category config`): robot as a Wi-Fi
    client → `wlP1p1s0 wireless … presumed flaky multicast, use for SPDP only`; robot as hotspot
    AP → no "wireless" tag, `presumed robust multicast support, use for everything`. On the
    hotspot with 3 image subscribers: ~24 MB/s IP multicast with the default, 0 with `spdp`.
    With a client associated the AP sends multicast at its lowest rate: the camera fell to ~3 Hz
    on 2026-12-01.
  - Only the hotspot needs it; as a Wi-Fi client (home, travel router) it is already Cyclone's
    behaviour. Always on, so the hotspot can't throttle the camera again.
  - **Robot:** `~/.bashrc` (not in git), block under `export ROS_DOMAIN_ID=62`:
    `export CYCLONEDDS_URI='<CycloneDDS><Domain><General><AllowMulticast>spdp</AllowMulticast></General></Domain></CycloneDDS>'`.
    Since 2026-12-14 the line also holds `<Internal><SocketReceiveBufferSize max="8MB"/></Internal>`
    (see *SLAM freezes*).
    Backup `~/.bashrc.bak-2026-12-02`; undo = delete the block. Every interactive shell gets it,
    including Robot Bringup (`bash -ic`). **Re-add after a Yahboom image restore.**
  - **PC:** `robot/robot-link.sh` always sets it, plus the interface pin when one is chosen.
  - Checked: camera bringup OK; localhost-only replays (domain 77) still discover; PC ↔ robot
    on home Wi-Fi and on the travel router (table above).

- **SLAM freezes: the robot's receive buffer is too small (found 2026-12-10).**
  - Symptom: `rtabmap` stops updating the map and logs `Did not receive data since 5 seconds`,
    while every input topic still publishes.
  - Likely cause: a raw camera image is ~900 KB, but `net.core.rmem_max` was 208 KB (Ubuntu's
    default). rtabmap's socket was dropping ~1,100 packets/s.
  - Test fix (12-10): `sudo sysctl -w net.core.rmem_max=16777216`, plus
    `<Internal><SocketReceiveBufferSize min="8MB"/></Internal>` in `CYCLONEDDS_URI` for rtabmap.
    Drops went to 0, `rgb0/image` from ~15 to 25 Hz, and SLAM was still updating 30 min later.
  - **Permanent since 2026-12-14, both parts on the robot:**
    1. `/etc/sysctl.d/60-a1-dds-buffers.conf` (copy in `robot/config/`) raises `net.core.rmem_max`
       to 16 MB at every boot. Install: `sudo cp robot/config/60-a1-dds-buffers.conf /etc/sysctl.d/
       && sudo sysctl --system`.
    2. `~/.bashrc`: `<Internal><SocketReceiveBufferSize max="8MB"/></Internal>` added to the
       `CYCLONEDDS_URI` line (backup `~/.bashrc.bak-2026-12-14`), so every ROS program asks for it,
       Robot Bringup included.
  - Use `max`, **not `min`**: with `min="8MB"` and the limit not raised (e.g. after an image
    restore), every ROS program fails to start ("rcl node's rmw handle is invalid"). `max` takes
    what it can get. Measured receive buffer per program: 208 KB before; 2 MB with step 1 only;
    16 MB with both.
  - **Re-add both after a Yahboom image restore.** Checked 2026-12-14: after a reboot a ROS program
    gets 16 MB, and a 55-min SLAM run (3,109 map updates) had no "Did not receive data" warnings.
  - The 12-08 demo probably had the same fault: SLAM's last update was 19:23:35 and the robot got
    stuck at 19:23:36. Strong timing match, not proven.
  - Check: `nstat -az UdpRcvbufErrors` on the robot should not grow while SLAM runs.

## Change log
| Date | Change |
|---|---|
| 2026-12-02 | File created from `dev-env.md` *Networking*. Travel router (profiles, priorities, reserved IP, repeater, measurements), `a1-router` SSH alias, Remmina profile, `robot-link.sh` auto-picks the router interface |
| 2026-12-10 | SLAM freeze traced to the robot's UDP receive buffer (temporary fix); `robot-link.sh` falls back to the default-route interface |
| 2026-12-14 | Robot receive-buffer fix made permanent (sysctl.d file + `max="8MB"` in `~/.bashrc`) |
