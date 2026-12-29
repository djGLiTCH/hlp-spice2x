<!--
hlp-spice2x (spice2x to GP2040-CE Host Lighting bridge)
Filename: README.md
Folder: (repository root)
https://github.com/djGLiTCH/hlp-spice2x
SPDX-FileCopyrightText: (C) 2026 Jacob Simpson (DJ GLiTCH)
SPDX-License-Identifier: GPL-3.0-or-later
See LICENSES/GPL-3.0-or-later.txt at the repository root.
-->

# hlp-spice2x

hlp-spice2x drives the RGB LEDs and reactive LEDs of a
[GP2040-CE][gp2040-ce] controller from the cabinet lighting of games running
under [spice2x][spice2x].

spice2x reports every light the running game drives through its Spice API.
The bridge polls that list and colours the matching controls on the board, so
the lighting of an IIDX or SDVX cabinet shows on the controller.

## How it works

The board's Host Lighting add-on exposes a vendor HID interface carrying the
Host Lighting Protocol (HLP), which lets a host take over the LEDs frame by
frame. The bridge sits between the game and the board.

```
spice2x  --(Spice API, TCP/JSON)-->  hlp-spice2x  --(HID)-->  GP2040-CE board
```

A **profile** is a JSON file that maps the game's lights to the board's
controls. Light names differ from game to game, so each game has its own
profile. A profile names controls (`B1`, `S2`, `Up`) and not LED indexes. The
bridge stages a colour by the control's name and the firmware resolves it to
the LEDs that board has for it, so one profile works across board layouts.

The bridge requires a board on HLP v1.0 or a later 1.x version. See
[Firmware](#firmware) and [Protocol version](#protocol-version).

## Example host implementation

The bridge is also an example of a host application built on
[gp2040ce-hostlighting][hostlighting], the reference host for the Host
Lighting Protocol. The library speaks the protocol and runs its whole host
flow. It claims the board, shares it with other applications, and follows
changes to the board's configuration. The bridge decides what to show.

The parts to read, in the order a host does them:

| Where | What it shows |
|---|---|
| `hlp.REQUIRED`, `hlp.requirements` | What the bridge needs a board to list in `HELLO`, with the addressing modes a profile uses |
| `hlp.HostLightingCapabilities` | Answering call sites from the library's cache of the pages |
| `bridge.run` | The loop on the library's `Session`: the claim, the events, the pages read again, the frames and the reconnect |
| `bridge.staging_for` | How each target reaches the board's lights: by action, by kind, by light ordinal or as an LED run |
| `bridge.frame_for` | A frame as the library's `Frame`, in the order of the passes |
| `tests/boards.py` | The library's model board, wired from lights and controls named as a profile names them, so the host flow is tested without hardware |

What a host on this protocol does:

- It requires HLP v1.0 or a later 1.x version, then gates on capabilities.
  `HELLO` lists the commands, pages, request flags, addressing modes, pixel
  formats and events a board implements.
- It claims the board before driving it. The claim keeps applications sharing
  a board apart, and its generation lets the board refuse a host that has not
  yet seen a change of holder.
- It lets the board resolve names. `STAGE` by action reaches every light of a
  control, so a host that names only controls needs no table of LEDs.
- It watches the state token. The token changes whenever the board's lights
  or controls do, and the Summary's change counters name the pages to read
  again.

The protocol is specified in [docs/host-lighting.md][spec] on GP2040-CE `main`,
which can change with versions after GP2040-CE v0.8.0.

## Requirements

- A GP2040-CE board on HLP v1.0 or a later 1.x version. Enable the Host
  Lighting add-on in the web configurator under Configuration, Add-Ons
  Configuration, Host Lighting Configuration. See [Firmware](#firmware).
- spice2x started with `-api PORT`, and with `-apipass PASS` where a password
  is wanted.
- Python 3.14 or later, and [gp2040ce-hostlighting][hostlighting] v1.2.2
  or later, which pip installs from PyPI with the bridge. hidapi has no wheels
  for Python 3.15 yet, so on 3.15 pip builds it from source, which needs a C
  compiler.

## Firmware

A board needs the [official GP2040-CE stable release][gp2040-ce-latest],
v0.8.0 or newer, with the Host Lighting add-on enabled. The add-on is off by
default. Enable it in the web configurator.

The [HLP v1.0 builds][hlp-v1.0] were only for use until v0.8.0 was released.
Update a board that has one to the official GP2040-CE stable release.

## Protocol version

The bridge requires HLP v1.0 or a later 1.x version. It finds a board by the
protocol's USB usage, which is the major version, and reads the full version
from `HELLO`.

The bridge does not open a board on another major version. The message asks
for an update of the board's firmware or hlp-spice2x. The bridge cannot read
that board's ID, which has two effects:

- With `--board-id` set to that board, the message cannot name it. Instead it
  mentions that a board was found on another major version.
- A board that returns on another major version during a run is not recognised,
  so the bridge keeps waiting for it.

The bridge decides everything else from the capabilities the board lists, so a
later 1.x board is driven the same way.

| The board lists | What the bridge does with it |
|---|---|
| `CLAIM`, `CONFIGURE`, `STAGE`, `CLEAR`, the request flags, and pages 1, 3, 8 and 12 | Required. Without them the bridge stops and names what is missing. |
| The addressing modes | Required as the profile uses them. A control name is staged by action. `CASE`, `TURBO`, `PLED1`-`PLED4` and any light kind named by its firmware name are staged by kind, an `index` by light and a `range` as an LED run. The modes are checked again once the names are resolved. |
| Page 10, the controls | The startup warnings tell a mapped control the board does not have from one it has with no LED. |
| Page 3, the names | The firmware's name for each action and kind of light. At startup, and when the board returns, the bridge looks up each control the profile names and stages it by the value the board's firmware gives it. A profile can use any of these names, so a control a later firmware adds needs no new bridge. A name the firmware does not have is reported and lights nothing. Page 3's names of other values, such as D-pad modes and button layouts, name no control. |
| Page 2, the input modes, and page 4, the boot holds | Not read. `hardware_probe` prints them. |
| `SUBSCRIBE` and the `STATE_CHANGED` event | The bridge learns of a change on the board from an event. With or without them it reads page 1 at least once a second. |
| The RGBW pixel format, on a chain the Summary flags as having a white channel | A white component in a profile colour is sent. |
| Page 14, the reactive LEDs, and staging by reactive LED action | A control name also lights the reactive LEDs of its action. Each shows the brightest channel of the control's colour, and the board's brightness does not apply to it. An `index` or a kind of light does not reach them. A reactive LED the profile does not light reacts to its button as usual, or shows the Lighting Report add-on's level once the add-on sets one. With `--no-reactive-leds` they all do. The startup lines show which ones the profile lights. |

The bridge prints what it read at startup. On a Haute42 COSMOX M Ultra Gen 2
with two reactive LEDs the lines look like this:

```
board: Haute42|COSMOX M Ultra Gen 2 (v0.8.0-Beta2-27-ge15035d)
board speaks HLP v1.0: 46 lights on 46 LEDs, 2 reactive LEDs, renders at 40 Hz, GRB chain (white channel: no), state changes by event
takeover: whole frame, 2000 ms keepalive, applying board brightness
controls the board gives more than one light, all of which will be lit: L3, Up
reactive LEDs light with these mapped controls: B1, B2
streaming at 40 fps (matching the board's render rate)
```

## Sharing a board

Several applications can have a board's lighting interface open at once. They
coordinate through the protocol's claim.

- At startup the bridge claims the lights under the name `hlp-spice2x`. If
  another application holds them, it stops and names that application. Close
  that application, or pass `--force` to take the lights over from it.
- While it runs it renews the claim several times per keepalive timeout.
- If another application takes the lights over, the bridge reports it, stops
  sending frames, and waits. When the board is unclaimed again, the bridge
  claims the lights and carries on.
- When it stops it gives the claim up, and the board returns to its own
  animations at once.

## Install

```
pip install hlp-spice2x
```

## Quick start

With the game running, list the lights it exposes:

```
hlp-spice2x --port 1337 --list-lights
```

Write a profile skeleton listing every one of them:

```
hlp-spice2x --port 1337 --write-profile iidx.json
```

The skeleton writes the red, green and blue lights of one fixture as a
single entry. Open `iidx.json` and fill in the `button` field of each light
or fixture to map. Leave the rest empty. Then run the bridge:

```
hlp-spice2x --port 1337 --profile iidx.json
```

Press Ctrl-C to stop, or close the game. Both return the board to its own
animations. If the bridge is killed, the board restores its animations when
the keepalive timeout ends, 2 s by default.

If the board leaves the bus, as it does when another application or the web
configurator reboots it, the bridge reports it and waits. In XInput Auto the
board also leaves and returns after a suspend, as when a USB switch moves it or
the PC resumes from sleep. When the board returns, the bridge starts again on
it.

The run reports what it read from the board, warns about anything in the
profile this board cannot light, names any profile light the game does not
have, and prints a summary when it stops:

```
1182 frames in 29.6s (40.0/s published), 0 frames unacknowledged
claim given up, on-board animations restored
```

## Profile format

```json
{
  "lights": {
    "P1 Button 1": { "button": "B1", "colour": "FF0000" },
    "P1 Start":    { "button": "S2", "colour": "FFAA00" },
    "Neon Left":   { "range": [16, 30], "colour": "FF00FF" },
    "Woofer B":    { "button": "E2", "channel": "B" },
    "Top Panel":   { "button": "E1", "channels": { "R": "Top Panel R",
                                                   "G": "Top Panel G",
                                                   "B": "Top Panel B" } }
  }
}
```

- `button` names a control: `Up Down Left Right B1 B2 B3 B4 L1 R1 L2 R2 S1
  S2 L3 R3 A1 A2 A3 A4` and `E1`-`E12`. `PLED1`-`PLED4`, `TURBO` and `CASE`
  name the player LEDs, the turbo lights and the case strip. An empty
  `button` ignores that light. Where a control has several lights, such as a
  layout with two Up buttons, all of them are lit.
- `index` picks one light of a control, counting as the board's Lights page
  lists them. `{ "button": "UP", "index": 1 }` is the second Up button on a
  layout that has two. Where the control has no such light, the bridge does
  not start.
- `range` addresses raw LED indexes as `[start, count]`, for lights that
  belong to no control. It is tied to the board it was written for.
- `colour` is `RRGGBB` hex, scaled by how brightly the game drives that
  light. `color` is accepted too. The default is white. Eight digits as
  `RRGGBBWW` ask for the board's white channel, which needs a GRBW or RGBW
  chain. On any other chain the white is dropped, the colour is sent as RGB,
  and the reason is printed once at startup.
- `channel` marks a light as the `R`, `G`, `B` or `W` of a fixture, in place
  of a `colour`. It lights in that primary colour, scaled by the game.
- `channels` makes an entry a fixture. It names the game's light for each
  channel, and the entry's one `button`, `index` or `range` maps all of them.

The three forms differ in how portable they are:

| Form | Portability |
|---|---|
| `button` | Works on any board. |
| `index` | The control is portable. The light it picks depends on that board's Lights page. |
| `range` | Tied to one board. |

Cabinet lights are mostly single-colour, so the game reports an intensity
from 0.0 to 1.0 and the profile supplies the colour. Some fixtures are RGB,
and the game drives each channel as a light of its own. Two lights mapped to
the same control add together and clamp, so a fixture's channels mix to the
colour the game asks for. The [profiles README][profiles-readme] sets out
each form.

## Options

| Option | Effect |
|---|---|
| `--port N` | The port passed to spice2x's `-api`. 1337 is the usual choice. spice2x has no default. |
| `--password PASS` | Matches spice2x's `-apipass`. Required where one is set, since the traffic is then encrypted. |
| `--host ADDR` | Where spice2x listens, default `127.0.0.1`. Needed only when the game runs on another machine. |
| `--overlay` | Colour only the mapped controls and leave the rest animating. Without it the whole frame is taken and unmapped RGB LEDs are off. |
| `--full-brightness` | Ignore the board's configured brightness and render the colours the game asks for. |
| `--no-reactive-leds` | Leave all of the board's reactive LEDs to react to their buttons, or to show the Lighting Report add-on's levels once it sets them. Without it the ones the profile lights follow the game, and a press does not light them. |
| `--fps N` | Poll rate. The default is the board's render rate, up to 120. Where the board states none it is 60. |
| `--list-boards` | List the attached boards by factory ID, label, protocol version and firmware, then exit. A board on another major version of the protocol is not listed, and a message asks for an update of its firmware or hlp-spice2x. Takes no board over and needs no game. |
| `--board-id PREFIX` | Pick one of several connected boards by the prefix of its factory ID. `--list-boards` shows the IDs. |
| `--dry-run` | Print frames and drive no board. The HID interface is not opened. |
| `--timeout MS` | Keepalive timeout, 100 to 10000 ms, default 2000. The board restores its animations when it hears nothing from the host for this long. |
| `--force` | Take the board's lights over from another application that holds them. Without it the bridge stops. See [Sharing a board](#sharing-a-board). |
| `-d`, `--debug` | Log to stderr at debug level, each report to and from the board in hex. The lines the bridge prints are left out of the log. |
| `-v`, `--version` | Print the bridge's version, the gp2040ce-hostlighting and Python it runs on, and the copyright, then exit. |

`--list-lights`, `--write-profile` and `--dry-run` talk to spice2x alone, so a
profile can be built and checked on the game PC with no board attached. A dry
run has no board to resolve an `index` entry against, so it shows those
entries as the profile wrote them, such as `Up[1]`. `--list-boards` talks to
the boards alone.

## Notes

Frames are sent only when something changes. While nothing does, the bridge
renews the claim every third of the keepalive timeout, which holds the
takeover.

The bridge streams at the board's render rate, up to 120 frames per second.

In overlay mode the unmapped LEDs show the board's own animations. While those
animations are idle, after the board's LED idle timeout, the unmapped LEDs are
off. A press of a lit control wakes them.

## Lighting Report add-on

The bridge does not use spice2x's built-in HID lights feature. The firmware's
Lighting Report add-on, off by default, gives that feature a board to drive. It
presents a red, green and blue HID output value for each light, named after
the light and channel, such as `B1 R`. From GP2040-CE v0.8.1 it also presents
a level for each reactive LED, named after its button, such as `B1 LED`. It
needs neither the Host Lighting add-on nor the bridge, so for lights bound by
name in spice2x it is the simpler choice.

Both can be used on one board. While the bridge holds the lights, its frames
show over the report's values. After the bridge gives the claim up, the board
shows the report's last values, not its animations, until USB suspends,
unmounts or resets. A reactive LED the bridge does not light shows the
report's level once the report has set one, and otherwise reacts to its
button.

## Tests

The tests run from a clone of the repository:

```
git clone https://github.com/djGLiTCH/hlp-spice2x
cd hlp-spice2x
pip install -e ".[dev]"
pytest
```

The suite needs no board. It runs the bridge against gp2040ce-hostlighting's
model board, which answers as the firmware does and keeps the protocol's
timing on a clock the tests control. Some tests load the model board from a
capture of a Haute42 COSMOX M Ultra Gen 2, which gp2040ce-hostlighting ships
from v1.2.1. The `dev` extra installs v1.2.2 or later. The capture's two
reactive LEDs were added to the board's settings only to test the reactive
LED feature. A stock M Ultra Gen 2 has none.

Some checks need a board. They show what a board reports about itself,
whether each light is addressed correctly, whether the staging order holds,
whether the whole program works from its own entry point, and whether RGB
fixtures show the colours the game mixes.

```
python -m tests.hardware_probe     # read-only, safe to run mid-game
python -m tests.hardware_lights    # eleven phases, watched by eye
python -m tests.hardware_bridge    # the whole program for 30 s
python -m tests.hardware_fixture   # two RGB fixtures for 17 s, watched by eye
```

[tests/README.md][tests-readme] describes each test file and how to run it.

Each release also carries the simulator package, an `hlp-spice2x-simulator`
zip. It runs `tests.hardware_bridge` against an attached board with no clone
and no game. [simulator/README.md][simulator-readme] describes it.

## Changelog

[CHANGELOG.md][changelog] lists what changed in each release and anything
that needs action when upgrading.

## Licence

GPL-3.0-or-later, (C) 2026 Jacob Simpson. Each file carries its SPDX header,
and `REUSE.toml` covers `profiles/example.json`, which cannot. The licence
text is in [LICENSE][licence], and the same text is in
[`LICENSES/`][licences] for REUSE.

The protocol layer is [gp2040ce-hostlighting][hostlighting], a separate
package, also GPL-3.0-or-later. `hlp_spice2x/hlp.py` holds the bridge's own
part: the control names, what it requires of a board and its messages.

[gp2040-ce]: https://github.com/OpenStickCommunity/GP2040-CE
[spice2x]: https://github.com/spice2x/spice2x.github.io
[hostlighting]: https://github.com/djGLiTCH/gp2040ce-hostlighting
[profiles-readme]: https://github.com/djGLiTCH/hlp-spice2x/blob/main/profiles/README.md
[tests-readme]: https://github.com/djGLiTCH/hlp-spice2x/blob/main/tests/README.md
[simulator-readme]: https://github.com/djGLiTCH/hlp-spice2x/blob/main/simulator/README.md
[changelog]: https://github.com/djGLiTCH/hlp-spice2x/blob/main/CHANGELOG.md
[licence]: https://github.com/djGLiTCH/hlp-spice2x/blob/main/LICENSE
[licences]: https://github.com/djGLiTCH/hlp-spice2x/blob/main/LICENSES/GPL-3.0-or-later.txt
[spec]: https://github.com/OpenStickCommunity/GP2040-CE/blob/main/docs/host-lighting.md
[gp2040-ce-latest]: https://github.com/OpenStickCommunity/GP2040-CE/releases/latest
[hlp-v1.0]: https://github.com/djGLiTCH/GP2040-CE/releases/tag/HLP_v1.0
