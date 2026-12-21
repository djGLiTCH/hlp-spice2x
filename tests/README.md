<!--
hlp-spice2x (spice2x to GP2040-CE Host Lighting bridge)
Filename: README.md
Folder: tests
https://github.com/djGLiTCH/hlp-spice2x
SPDX-FileCopyrightText: (C) 2026 Jacob Simpson (DJ GLiTCH)
SPDX-License-Identifier: GPL-3.0-or-later
See LICENSES/GPL-3.0-or-later.txt at the repository root.
-->

# Tests

This directory holds automated tests and hardware checks.

The automated tests run under pytest and need no hardware. They show that the
code does what it is meant to.

The hardware checks need a board attached, on HLP v1.0 or a later 1.x version.
They take its lighting over while they run, and show that a board behaves as
the protocol says. Run them after a change to staging, against a board that
behaves unexpectedly, or to see what a board reports when implementing Host
Lighting support in another host.

## Running the automated tests

```
pip install -e ".[dev]"
pytest
```

The automated suite does not touch USB, so it can run with a board attached
and a game running.

The hardware checks are named `hardware_*.py`, so pytest does not collect
them, and importing one runs nothing.

## The automated tests

| File | What it covers |
|---|---|
| `test_capabilities.py` | What the bridge agrees to at connect: HLP v1.0 or a later 1.x version, each capability it needs and each it can do without, `SET_KEYBOARD_MAPPING` and pages 2 and 4 among them, page 11 not read whichever buttons the keyboard interface sends as keys, the Summary and its white channel flag, and reading again only the pages whose change counter moved. |
| `test_staging.py` | How a frame reaches the board's lights: control names by action, the case strip by kind, one light by index, raw ranges, the white channel, the order the passes are emitted in, and which report is answered. Also each control resolved through page 3, a name only page 3 gives, a name of page 3's other enums that names no control, and the startup checks that name controls the firmware or the board lacks or cannot light. |
| `test_reactive_leds.py` | How a frame reaches the reactive LEDs: each at the brightest channel of its control's colour, the ones that keep reacting to their buttons, the startup lines that say which is which, boards that do not list page 14 or have no reactive LED, one added during a run, and `--no-reactive-leds`. |
| `test_captured_board.py` | The bridge, the probe and the lights check against a capture of a Haute42 COSMOX M Ultra Gen 2: the startup lines, the LEDs each control reaches, the controls the board lacks or cannot light, its two reactive LEDs, and the M Ultra in `boards.py` driven as the capture is. |
| `test_loop_resilience.py` | The run loop against a board that changes, is shared, or stops answering: the claim and its renewal, another application taking the lights over and giving them up, a lapsed claim, a takeover that ended, a configuration change, an unacknowledged frame, and a board that leaves the bus and returns, its page 3 names read again, or leaves again during its restart. |
| `test_profile.py` | Profile parsing, channels and fixtures, the grouping the skeleton writes, the control names and the firmware's name for each, resolution through page 3, and frame resolution. |
| `test_cli.py` | Argument handling, `--version`, the `--debug` log, `--list-boards`, fixtures in `--list-lights` and `--write-profile`, and the paths that exit before connecting. |
| `test_spiceapi.py` | The Spice API client against the stub server: one RC4 keystream per connection, NUL framing across repeated calls, a light state that is not a number, and a game that closes the connection raising a ConnectionError, which the bridge treats as a normal ending. |
| `test_device_errors.py` | Finding a board: the bridge's messages when no board, or more than one, can be chosen, a board with an unsupported protocol version refused at startup and when it returns, the listing of the boards, and a frame or a run when the board goes away. |
| `test_hardware_checks.py` | The hardware checks below, run against the model board: the probe, its table checks, its checks of pages 2, 4 and 14 and the names it gives input mode groups, actions and light kinds, the whole lights check on the board's clock and its page 3 names, both checks on a board without `SET_KEYBOARD_MAPPING`, and the profiles the end-to-end and fixture checks write. |

The protocol's transport, decoders, claim and `Session` are
gp2040ce-hostlighting's, tested in its own suite.

## The model board

The tests run on gp2040ce-hostlighting's `ModelBoard`, which answers as the
firmware does and follows the protocol's timing, claim, events and change
counters on a clock the test controls. It sits where hidapi sits, so requests
travel through the library's real transport.

`boards.py` wires one from a description in the bridge's own terms. Each
light is named by the control or kind of light it belongs to, with its first
LED, and each control by its key and action. What its firmware lists in
`HELLO` is set by ModelBoard's attributes:

```python
from gp2040ce_hostlighting import protocol as hl
from tests.boards import M_ULTRA_CONTROLS, M_ULTRA_LIGHTS, Board

board = Board(lights=M_ULTRA_LIGHTS, controls=M_ULTRA_CONTROLS, events=set())
device = board.open()          # a HostLightingDevice driving the model board
```

A test acts as another application, the user or the bus would:

```python
board.take_over(name=b'MESH')    # another application takes the claim
board.let_go()                   # the claim ends
board.suspend(); board.resume()  # a USB suspend ends the takeover
board.rewire(controls=...)       # a profile switch, which changes the state token
board.unplug(); board.replug()   # the board leaves the bus and returns
```

It can also fail on request, which the resilience tests use:

```python
board.drop.add(hl.CMD_GET_PAGE)                    # leave that command unanswered
board.reject[hl.CMD_STAGE] = hl.STATUS_UNSUPPORTED  # answer it with that status
board.hooks.append(callback)                       # run something before each request
```

`on_clock(monkeypatch, board)` runs the bridge and the library on the board's
clock, so a wait takes no real time. `attach(monkeypatch, *boards)`, from the
library, makes discovery find several boards, for the tests that pick one of
several. `ScriptedConnection` is a spice2x connection that answers a scripted
run of polls, each of which can act on the board first, then ends the run as
Ctrl-C does.

`M_ULTRA_LIGHTS` is the Lights page of a Haute42 COSMOX M Ultra, with 46
lights. Two controls have two lights each, and the case strip has 30.
`M_ULTRA_CONTROLS` is the same board's Controls page: 21 pins, Up and L3 on
two pins each, a turbo pin, and four controls wired but unlit.

gp2040ce-hostlighting 1.2.1 ships a capture of a Haute42 COSMOX M Ultra Gen 2
on HLP v1.0, as `HAUTE42_COSMOX_M_ULTRA_GEN2`. It holds the board's `HELLO`,
page 0's strings and every page it lists. `ModelBoard.from_capture()` loads a
model board that answers as that board did. `test_captured_board.py` checks
that the M Ultra above is driven as the capture is.

The capture has two reactive LEDs, on GP15 for B1 and GP22 for B2. They were
added to the board's settings only to test the reactive LED feature, and no
LEDs are wired to either pin. A stock M Ultra Gen 2 has no reactive LEDs, so
a capture of one lists none. The M Ultra in `boards.py` has them only when a
test adds them.

`stub_server.py` is the fake for the game side. It speaks the Spice API wire
format over a loopback socket, with a hook for animating its lights.

## The hardware checks

Each takes an optional board-ID prefix, for use with several boards attached.
`hlp-spice2x --list-boards` shows each board's ID. A check that lights the
board claims its lights first and stops if another application holds them. It
gives the claim up when it finishes, including on failure, which restores the
board's own animations.

The `hlp-*` commands of [gp2040ce-hostlighting][hostlighting] complement
these. `hlp-conformance` shows that a board's firmware follows the protocol,
`hlp-caps` prints every page it has, and `hlp-fill --exclusive` or
`hlp-stream` is a second application to try the bridge against. The library's
`hlp` command runs each as a subcommand, `hlp fill` for `hlp-fill`.

### hardware_probe.py

```
python -m tests.hardware_probe
```

The probe is read-only. It sends `HELLO` and `GET_PAGE` and nothing else, and
it claims nothing and stages nothing, so it can run during a game.

It prints, as the bridge reads it:

- the protocol version and the capabilities `HELLO` lists
- the board's identity
- its state, including the holder
- how many names page 3 gives for the firmware's actions and light kinds
- the Summary
- the lights, grouped by control, with a note against any control that has
  more than one
- the controls, one per line
- the reactive LEDs on page 14, with the pin, the control each follows and what
  it shows while pressed and released
- the input modes on page 2, with the web configurator's group for each,
  whether `SET_INPUT_MODE` accepts it, its lighting interface and its use of
  the USB host peripheral
- the boot holds on page 4, the buttons or pins held at plug-in and what each
  boots
- how long page 3 takes to read, as the bridge reads it before each claim

It names each action and light kind as a profile would, by its short name
else by the firmware's name, and lists any short name the firmware lacks.

It checks:

- the two tables against the Summary's counts and against each other
- page 14 against the Summary's total, and that `HELLO` lists staging by
  reactive LED and by reactive LED action
- that page 2 leaves out the config mode and lists the mode the board is in
  with the lighting interface
- that page 2 accepts a mode that needs the USB host peripheral only while it
  is enabled
- that each input mode page 4 boots is one page 2 lists

It exits non-zero if a check fails. A board that does not list page 2, 4 or 14
is shown without it.

Run it first against any board, and first when the bridge behaves
unexpectedly. A board that does not list page 3 is shown as lacking it, and the
probe stops there, as the bridge does.

### hardware_lights.py

```
python -m tests.hardware_lights
```

The lights check has eleven phases and takes about a hundred seconds. Each
phase announces what should be visible before it starts. Run it after
changing anything that touches staging.

Every control it uses comes from what the board reports. A phase with nothing
to show on a given board says so and is skipped. Each control is named by the
board's page 3, so a phase names the control it lights.

Phase 2 lights every light on the Lights page one at a time, by ordinal. A
control with two lights shows them separately, and an ordinal addressing the
wrong LED shows as a light out of sequence.

Phase 7 shows the staging order in four still frames on one control that has
two lights. An entry naming one light wins over the control's name, including
when it asks for black.

The lights check also reports an unacknowledged or refused frame and a
takeover that did not last its keepalive, and exits non-zero if there was any.

### hardware_bridge.py

```
python -m tests.hardware_bridge
```

The simulator package on each release runs this check with no clone. Its
README is [simulator/README.md][simulator-readme].

This check runs the whole program. It stands up a fake Spice API on a
loopback port, writes a profile to disk, and invokes the command line entry
point as a shell would, for 30 s, ending with a real interrupt. Argument
parsing, profile loading, discovery, the handshake, the claim and its
renewal, the polling loop, the watch on the board's state and the shutdown
are all the real ones.

The profile it writes is generated from what the board reports and is left on
disk as an example for that board. It uses control names and per-light
indexes, and no raw ranges.

Two things to watch:

- Whether the loop keeps up. The check reports the rate achieved and how many
  frames went unacknowledged.
- Whether anything survives between runs. On a second run straight after the
  first, a light holding a colour from the previous run in the first second
  is a pixel that was not staged.

### hardware_fixture.py

```
python -m tests.hardware_fixture
```

This check shows two RGB fixtures, each driven as three lights as some games
do. It runs the whole program as `hardware_bridge.py` does, for 17 s. The
profile it writes maps the fixtures to the board's first two controls:

- the first by a fixture entry, whose one button maps all three lights
- the second by three `channel` entries, one per light

Both fixtures step through eight colours a watcher can tell apart, and the
check prints each step as it starts. The two always show contrasting colours,
so a swap between them shows as well.

## Which to run

| Situation | Run |
|---|---|
| Any change to the code | `pytest` |
| A new board | `python -m tests.hardware_probe` |
| A change to how frames are staged, or to the order of the passes | `python -m tests.hardware_lights` |
| A change to the run loop, the claim handling, the command line or profile loading | `python -m tests.hardware_bridge`, twice |
| A change to channels or fixtures | `python -m tests.hardware_fixture`, watched |
| A board behaving unexpectedly | `hardware_probe` first, then the check closest to the behaviour |

A board is not required to contribute. The automated suite runs the bridge
and the hardware checks against the model board, and a change is pinned there
first. The hardware checks confirm behaviour on a real board.

[hostlighting]: https://github.com/djGLiTCH/gp2040ce-hostlighting
[simulator-readme]: https://github.com/djGLiTCH/hlp-spice2x/blob/main/simulator/README.md
