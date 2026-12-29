<!--
hlp-spice2x (spice2x to GP2040-CE Host Lighting bridge)
Filename: CHANGELOG.md
Folder: (repository root)
https://github.com/djGLiTCH/hlp-spice2x
SPDX-FileCopyrightText: (C) 2026 Jacob Simpson (DJ GLiTCH)
SPDX-License-Identifier: GPL-3.0-or-later
See LICENSES/GPL-3.0-or-later.txt at the repository root.
-->

# Changelog

Notable changes to this project, newest first.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and
versions follow [semantic versioning](https://semver.org/spec/v2.0.0.html). While
the major version is 0, a minor bump is where breaking changes go.

## [Unreleased]

## [1.3.2] - 2026-12-29

The bridge works as in v1.3.1, but its firmware message now leads only to the
official GP2040-CE releases.

### Changed

- The firmware links and messages lead to the latest official GP2040-CE stable
  release, now that v0.8.0 is out.
- gp2040ce-hostlighting v1.2.2 or later is required, for the bridge and the
  tests, so every install has the version the tests are checked against. The
  bridge works as with v1.2.0.
- The README describes the level of each reactive LED that the Lighting
  Report add-on presents from GP2040-CE v0.8.1. A reactive LED the bridge
  does not light shows that level once it is set, instead of reacting to its
  button.

## [1.3.1] - 2026-12-21

Only the tests and the hardware checks have changed. The bridge works as in
1.3.0.

### Added

- `tests/test_captured_board.py` runs the bridge, the probe and the lights
  check against a capture of a Haute42 COSMOX M Ultra Gen 2. It also checks
  that the M Ultra the other tests describe by hand is driven the same way.
  The capture's two reactive LEDs were added to the board's settings only to
  test the reactive LED feature. A stock M Ultra Gen 2 has none.

### Changed

- gp2040ce-hostlighting 1.2.1 or later is required for the tests, as it ships
  the capture. The bridge still requires 1.2.0 or later.

### Fixed

- `tests/hardware_lights.py` left the library's log level at INFO, so a test
  of `--debug` after it got no trace lines. The check now puts the log back as
  it found it, including when no board can be opened.

## [1.3.0] - 2026-12-20

**HLP has been reset to v1.0.** GP2040-CE includes HLP from v0.8.0, so this is
its first public version. hlp-spice2x v1.3.0 only works with HLP v1.0, which
needs the GP2040-CE v0.8.0 stable release or newer. Boards with an earlier HLP
version need a firmware update.

The bridge now lights a board's reactive LEDs with the controls they follow.
These are the single-colour LEDs of the Reactive LED add-on.

Like 1.2.0, this is a minor version as an exception to semantic versioning. Only
beta and test builds had an earlier HLP version, and a profile needs no change.

### Added

- A control name also lights the reactive LEDs of its action. Each shows the
  brightest channel of the control's colour, and the board's brightness does
  not apply to it. An `index` or a kind of light does not reach them.
- A reactive LED the profile does not light reacts to its button as usual.
- A reactive LED that follows the game does not light on a press. With
  `--no-reactive-leds` they all react to their buttons instead.
- The startup line counts the reactive LEDs of a board that has any. Further
  lines show which ones the profile lights, and which react to their buttons.
- `hardware_probe` lists page 14, and checks it against the Summary's total
  and the addressing modes `HELLO` lists.

### Changed

- The message for a board on another major version of the protocol did not
  always mention what to update. It now asks for an update of the board's
  firmware or hlp-spice2x.
- When no board matched `--board-id`, a board on another major version was not
  mentioned. The message now mentions it, as its ID cannot be read.
- The firmware links lead to the HLP v1.0 builds until GP2040-CE v0.8.0 is
  released.
- gp2040ce-hostlighting 1.2.0 or later is required, as it supports HLP v1.0.
- A mapped control with a reactive LED but no RGB light was reported as having
  no LED. It is now lit and no longer reported, unless `--no-reactive-leds` is
  set.

## [1.2.0] - 2026-12-15

This version needs a board on HLP 2.1 or a later 2.x version. HLP 2.1 sends the
boot hold pins on page 4 as a 64-bit mask, so holds on GPIO 32 and above are
complete.

As an exception to semantic versioning, this is a minor version. HLP 2.0 was
only in beta and test builds. The lighting commands and the pages the bridge
reads are unchanged, so a profile needs no change.

### Changed

- A board on HLP v2.0 or earlier is refused, with a message to update its
  firmware. A board that returns on HLP v2.0 during a run ends the run with
  the same message.
- GP2040-CE v0.8.0-Beta1, v0.8.0-Beta2 and the `HLP_v2.0` builds have HLP 2.0,
  so the bridge refuses them.
- gp2040ce-hostlighting 1.1.1 or later is required. It supports HLP 2.1, and
  reports a board that returns with an unsupported protocol version.
- Firmware links point at the GP2040-CE releases, and at the `HLP_v2.1` test
  builds until GP2040-CE v0.8.0 is released. The README also links the
  HLP 2.1 specification in those builds.
- The message for a board on the pre-release 1.x protocol asks for a firmware
  update, and no longer offers hlp-spice2x v0.3.0.

### Fixed

- `--list-boards` showed that no Host Lighting interface was found when every
  attached board was refused. It now shows how many were found, and where to
  get firmware. The message for a board on the pre-release 1.x protocol is
  corrected in the same way.

## [1.1.0] - 2026-11-24

Profiles map RGB fixtures. A profile from 1.0 loads and runs as it did.

### Added

- A `channel` entry marks a light as the `R`, `G`, `B` or `W` of a fixture.
  It lights in that primary colour, in place of a `colour`.
- A fixture entry names the game's light for each channel under `channels`.
  Its one `button`, `index` or `range` maps all of them.
- `--write-profile` writes a fixture entry wherever the game has a light for
  each of R, G and B with the same name before the letter. A name that ends
  in R for right, such as `FX-R`, has no G or B to go with it and is left
  alone.
- `--list-lights` shows each fixture on one line, with the state of each
  channel.
- `tests/hardware_fixture.py` shows two fixtures on a board through the whole
  program, one mapped by a fixture entry and one by channel entries. The
  simulator package carries it.

### Changed

- The text after `--write-profile` points at the profiles README for the
  control names, in place of a list that left out page 3's names.
- A light state from spice2x that is not a finite number is reported as an
  error naming the light, in place of a Python traceback.
- A key given twice in one object of a profile, such as a light listed
  twice, is named in a warning at startup. The last one is used, as before.

## [1.0.2] - 2026-11-24

Each release carries the simulator package. The bridge is unchanged from
1.0.0.

### Added

- The `simulator` folder holds the simulator package's README and run
  scripts. The package runs the bridge against an attached board, with a
  stand-in for spice2x, so no game is needed.
- Each release has an `hlp-spice2x-simulator` zip. It holds the run scripts,
  the board checks and the wheels of hlp-spice2x and gp2040ce-hostlighting.

## [1.0.1] - 2026-11-23

hlp-spice2x is on PyPI. The bridge is unchanged from 1.0.0.

### Changed

- pip installs the bridge from PyPI with `pip install hlp-spice2x`. Git is no
  longer needed.
- The README's links to the repository's files are full URLs, so they work
  on PyPI.
- The package metadata names the source, the changelog and the issues.

## [1.0.0] - 2026-11-23

This version speaks HLP 2.0, the final protocol, which GP2040-CE carries from
0.8.0. It is the first stable release. The lighting commands and the pages the
bridge reads are as in 0.9.2, so a profile needs no change.

### Breaking

- GP2040-CE 0.8.0 or later is required. Until 0.8.0 is released, the
  `HLP_v2.0` builds carry Host Lighting for every board. Builds of the HLP
  v2.0 release candidates are not supported.

### Changed

- gp2040ce-hostlighting 1.0 or later is required, and pip installs it from
  PyPI. Git is needed only to install the bridge from GitHub.
- Firmware links point at the GP2040-CE releases, and at the `HLP_v2.0`
  builds while no 0.8.0 or later release is out. The protocol link points at
  `docs/host-lighting.md` in GP2040-CE.
- The message for a run that finds no board explains that Host Lighting is in
  GP2040-CE 0.8.0 and later.

## [0.9.2] - 2026-11-14

This version speaks HLP v2.0 release candidate 18 (`HLP_v2.0-rc18`). It is a
pre-release. Release candidate 18 adds a flags group to page 11, the keyboard
mapping. Its first bit marks the buttons the keyboard interface sends as keys,
which leave the controller's input. The bridge does not read page 11. The
lighting commands and the pages the bridge reads are unchanged.

### Breaking

- HLP v2.0 release candidate 18 or later is required. Earlier candidates are
  not supported.

### Changed

- gp2040ce-hostlighting 1.0.0rc8 reads page 11's flags. pip installs it with
  the bridge from its `v1.0.0rc8` tag on GitHub until 1.0.0 is on PyPI, with
  HLP v2.0 final.
- Firmware and protocol links point at the `HLP_v2.0-rc18` tag.

## [0.9.1] - 2026-11-13

This version speaks HLP v2.0 release candidate 17 (`HLP_v2.0-rc17`). It is a
pre-release. Release candidate 17 groups page 2's input modes as the web
configurator does, and names four more actions on page 3, the advanced SOCD
slots. It adds a keyboard interface and the Lighting Report add-on, two USB
functions, each off by default. With either on, the lighting interface has
another interface number and device path, and the bridge finds the board as
before. The lighting commands and the pages the bridge reads are unchanged.

### Breaking

- HLP v2.0 release candidate 17 or later is required. Earlier candidates are
  not supported.

### Added

- `hardware_probe` names each input mode's group on page 2.
- The README describes the Lighting Report add-on and how it and the bridge
  share a board.

### Changed

- gp2040ce-hostlighting 1.0.0rc7 names the groups. pip installs it with the
  bridge from its `v1.0.0rc7` tag on GitHub until 1.0.0 is on PyPI, with HLP
  v2.0 final.
- Firmware and protocol links point at the `HLP_v2.0-rc17` tag.

## [0.9.0] - 2026-11-06

This version speaks HLP v2.0 release candidate 14 (`HLP_v2.0-rc14`). It is a
pre-release. Release candidate 14 describes each input mode on page 2, names
more enums on page 3, and adds the boot holds on page 4. The lighting commands
and the pages the bridge reads are unchanged. In XInput Auto a bus reset after
a suspend makes the board leave the bus and return, and the bridge waits for it
as for a reboot.

### Breaking

- HLP v2.0 release candidate 14 or later is required. Earlier candidates are
  not supported.

### Added

- `hardware_probe` prints page 2's input modes, with whether `SET_INPUT_MODE`
  accepts each, page 4's boot holds and whether the USB host peripheral is
  enabled. It checks them against page 1 and each other, and prints how long
  page 3 takes to read.

### Changed

- gp2040ce-hostlighting 1.0.0rc6 reads the new pages. pip installs it with the
  bridge from its `v1.0.0rc6` tag on GitHub until 1.0.0 is on PyPI, with HLP
  v2.0 final.
- Firmware and protocol links point at the `HLP_v2.0-rc14` tag.

## [0.8.1] - 2026-10-30

This version speaks HLP v2.0 release candidate 12 (`HLP_v2.0-rc12`). It is a
pre-release. Release candidate 12 adds a setting, "Allow hosts to change the
keyboard mapping", off by default. While it is off, HELLO does not list
`SET_KEYBOARD_MAPPING` (0x34). The bridge never sends 0x34, so a board is driven
alike with the setting on or off.

### Changed

- gp2040ce-hostlighting 1.0.0rc5 knows the setting. pip installs it with the
  bridge from its `v1.0.0rc5` tag on GitHub until 1.0.0 is on PyPI, with HLP
  v2.0 final.
- Firmware and protocol links point at the `HLP_v2.0-rc12` tag.

## [0.8.0] - 2026-10-29

This version speaks HLP v2.0 release candidate 11 (`HLP_v2.0-rc11`). It is a
pre-release.

### Added

- A profile's `button` can be any name the board's page 3 gives an action or a
  kind of light, such as `BUTTON_PRESS_TURBO`. A button, action or light a
  later GP2040-CE firmware adds can be mapped without a new bridge.
- The first read of the game's lights names any profile light the game does
  not have, such as a misspelt one, which lights nothing.
- A dry run names each control name that is not a short name, since only a
  board's page 3 can check it.
- `hardware_probe` lists any short name the board's firmware does not have.

### Changed

- At startup, and when the board returns, the bridge looks up each control the
  profile names on the board's page 3. It stages the control by the value the
  board's firmware gives it, not by a value of its own. A name the firmware
  does not have is reported and lights nothing. Page 3 is read before the
  lights are claimed, since it takes about 0.3 s.
- A control name the bridge does not know is no longer a profile error. It is
  looked up on the board, and only a name no board can give is refused.
- The bridge requires page 3, which every HLP v2.0 build from release candidate
  10 lists. A board without it is refused, and the bridge names the page.
  `hardware_probe` shows such a board as lacking page 3 and stops there.
- `hardware_probe` and `hardware_lights` name each action and kind of light by
  the board's page 3.

## [0.7.0] - 2026-10-29

This version speaks HLP v2.0 release candidate 11 (`HLP_v2.0-rc11`). It is a
pre-release. Release candidate 11 renames page 1's group 1 and changes no byte
on the wire, so boards on release candidate 10 are driven as before.

### Added

- `hardware_probe` reads page 3, the firmware's names for its actions and light
  kinds. An action or kind no profile can name is shown by that name, such as
  `BUTTON_PRESS_TURBO` for action 32, where the probe showed `action 32`.

### Changed

- gp2040ce-hostlighting 1.0.0rc4 names page 1's group 1 Holder, where 1.0.0rc3
  named it Controller. pip installs it with the bridge from its `v1.0.0rc4` tag
  on GitHub until 1.0.0 is on PyPI, with HLP v2.0 final.
- `hardware_lights` and `hardware_probe` read the claim from the Holder group.
- Firmware and protocol links point at the `HLP_v2.0-rc11` tag.

## [0.6.0] - 2026-10-29

This version speaks HLP v2.0 release candidate 10 (`HLP_v2.0-rc10`). It is a
pre-release.

### Breaking

- Boards on HLP v2.0 rc9 and earlier are not driven. Release candidate 10
  moves the Lights page from page 11 to page 12, and page 1's State group grows
  from 9 to 10 bytes. On such a board the bridge stops and names the page the
  firmware lays out differently. Update the board to an HLP v2.0 rc10 build.

### Added

- `-v` and `--version` name the bridge's version, the gp2040ce-hostlighting
  and Python it runs on, and the copyright, as the library's commands do.
- `-d` and `--debug` log to stderr at debug level, each report to and from the
  board in hex, as the library's commands do.

### Changed

- gp2040ce-hostlighting 1.0.0rc3 speaks release candidate 10. pip installs it
  with the bridge from its `v1.0.0rc3` tag on GitHub until 1.0.0 is on PyPI,
  with HLP v2.0 final.
- The bridge's messages, the README and `hardware_probe` name the Lights page
  as page 12.
- Firmware and protocol links point at the `HLP_v2.0-rc10` tag.
- The help for `--board-id` and `--timeout` uses the library's words, the
  factory board ID and the keepalive timeout.
- Each file opens with the header gp2040ce-hostlighting uses, naming the
  project, the file and its folder, the repository, the copyright and the
  licence. `LICENSE` and `LICENSES/GPL-3.0-or-later.txt` hold the FSF's plain
  text of the licence, and `REUSE.toml` covers the example profile.

## [0.5.0] - 2026-10-26

This version is built on [gp2040ce-hostlighting][hostlighting], the reference
host for the Host Lighting Protocol. It is a pre-release, built against the
protocol's release candidate (`HLP_v2.0-rc9`).

### Breaking

- Python 3.14 or later is required. Python 3.9 to 3.13 are no longer
  supported.
- Boards on HLP v2.0 rc7 and earlier are not driven. The Summary (page 8) has
  grown from 28 to 30 bytes. Update the board to an HLP v2.0 rc9 build.

### Changed

- The protocol, the claim, the frames and the configuration pages come from
  gp2040ce-hostlighting, which pip installs with the bridge. hidapi comes
  through it.
- pip installs gp2040ce-hostlighting from its `v1.0.0rc1` tag on GitHub, which
  needs git. The library moves to PyPI at 1.0.0, with HLP v2.0 final.
- Whether a chain has a white emitter is the Summary's white channel flag. It
  was taken from the colour format.
- The first frame after each start, and after the board returns, clears the
  staged frame first.
- Page 1 is read at least once a second, with events or without, so a change
  whose event was lost is still seen. Without events it was read every 5 s.
- A configuration page read again after a change that goes unanswered is read
  at the next poll, without a warning. One the board refuses is warned of with
  its cause and tried again after 1 s.
- A give up that goes unanswered at the end of a run is warned of. The
  keepalive timeout restores the animations.
- The lines for the claim are the library's: "took the lights over" and "the
  lights are unclaimed again, so the claim was taken".
- A board of another protocol major, or one that does not list what the
  bridge needs, is refused in the library's words.

### Fixed

- On HLP v2.0 rc9 builds, the Summary was misread. A change to the
  board's lights or controls mid-run went unnoticed, and `hardware_probe`
  reported a mismatch.
- A refusal (status 4) another application received is no longer taken as the
  bridge's own. A refusal is the bridge's only when the holder and generation
  it shows would refuse the bridge's request.
- An interface that is found but does not answer as a board is reported as
  such. It was reported as no board matching an empty ID prefix.

### Removed

- The README's note on the first-boot fault of HLP v2.0 release candidates 1
  to 4.
- `tests/fake_board.py`. The tests run on gp2040ce-hostlighting's model board.

## [0.4.0] - 2026-10-13

This version speaks Host Lighting Protocol 2.0 only. It is a pre-release,
built against the protocol's release candidate (`HLP_v2.0-rc7`).

### Breaking

- Boards on the pre-release 1.x protocol (v1.0 to v1.4) are not driven.
  Update the board to an HLP 2.0 build, or stay on hlp-spice2x 0.3.0. A 1.x
  board is not found by its USB usage, and the bridge reports when one is
  attached.
- `--force` takes the board's lights over from another application that holds
  them. It no longer overrides the protocol version check.
- `--timeout` accepts 100 to 10000 ms, the range the firmware clamps to. It
  accepted up to 65535.
- A `range` is no longer refused at load for reaching past LED 99. The
  board's addressable limit is read from the board, and the part of a range
  past it is not sent.
- `TURBO`, `CASE` and `PLED1`-`PLED4` reach every light of their kind. On 1.x
  firmware `TURBO` and a player LED lit the first such light only.

### Added

- The claim on the board's lights. The bridge claims them as `hlp-spice2x`,
  stops if another application holds them, and renews the claim while it
  runs. If another application takes the lights over, the bridge waits and
  claims them again when the board is unclaimed.
- State changes by event. Where the board offers `SUBSCRIBE`, the bridge acts
  on a change of the board's configuration, of the holder or of the takeover
  when the event arrives. Otherwise it reads page 1 every 5 s.
- A frame the board dropped is staged again. When the takeover ends while the
  bridge holds the claim, the frame is staged again without waiting for the
  game to change a light.
- A board that leaves the bus is waited for. When another application or the
  web configurator reboots the board, the bridge reports it, looks for the
  same board once a second, and starts again on it when it returns. A board
  that stops answering on a static game screen is treated the same way.
- `--list-boards` and the no-board error report a board speaking another
  protocol major.
- `tests/test_hardware_checks.py` runs the hardware checks against the fake
  board.

### Changed

- Profiles are unchanged, and every control name maps to the same control.
  Names are staged by GP2040-CE's own action and light-kind values, which the
  firmware resolves to every light carrying them.
- The board is gated on the capabilities `HELLO` lists, never on its minor
  version.
- A frame has one answered report. Every report but the last is sent without
  a reply, and the last carries the commit. An unacknowledged frame is sent
  once more, then staged whole on the next change. The board is treated as
  lost only if it does not answer `HELLO` either.
- The default stream rate follows the board's render rate up to 120 frames
  per second. The limit was 60.
- The run ends by giving the claim up, which restores the board's animations.
  `RELEASE` is not sent.
- `hardware_probe` and the lights check are rewritten for 2.0. The lights
  check is now `python -m tests.hardware_lights`, and it claims the lights
  as the bridge does.
- Firmware and protocol links point at the `HLP_v2.0-rc7` tag.

### Removed

- `hardware_precedence`. Its four steps are phase 7 of `hardware_lights`.
- The startup probe of each control, the wait for a light table that had not
  been published, and the check of which lights the board skipped. HLP 2.0
  reports its lights completely from the start and announces every change.

## [0.3.0] - 2026-09-23

Host Lighting Protocol v1.4 support. Nothing that worked under 0.2.0 changes.

### Added

- The board's control table (page 6, protocol v1.4) is read at connect and
  whenever the LED map changes. A mapped control the board does not have is
  reported as not on this board. It was reported as having no LED. Page 6 is
  advisory. If it cannot be read, the bridge behaves as it did at v1.3.
- `hardware_probe` prints the control table, checks it against its own counts
  and against the light table's pins, and exits non-zero on a mismatch.
- `--list-boards`, listing each attached board's factory ID, label, protocol
  version and firmware without taking any over.

### Changed

- A board reporting v1.4 is driven as v1.4. It was clamped to v1.3.
- With several boards attached and no `--board-id`, the error names each
  board by label as well as by ID.
- Firmware links point at the HLP v1.4 test builds, and protocol links at the
  v1.4 specification by tag. They pointed at a branch that moves.

### Fixed

- `hlp_spice2x.__version__` was still 0.1.0 in v0.2.0.
- `hardware_lights` and `hardware_precedence` took the board over without
  clearing the staged frame, so a pixel staged by an earlier session or phase
  stayed lit. They now clear on every takeover, as the bridge does.

## [0.2.0] - 2026-08-18

Multi-version Host Lighting support. The bridge speaks v1.0 to v1.3, works out
at connect which one the attached board offers, and uses what that version
gives it. One profile and one command line work across all of them.

### Breaking

- A colour must be six hex digits, or eight for `RRGGBBWW`. A `0x` prefix,
  underscores, surrounding whitespace and any other length are refused.
  `"0xFF0000"` did not fail before. It lit blue.
- A `range` key holding nothing usable (`[]`, `0`, `null`, `""`) is an error.
  The light was dropped without a message.
- `--fps` no longer defaults to 60. It follows the board's own render rate where
  that is lower, so a board rendering at 40 Hz is streamed at 40. Passing `--fps`
  still overrides it.

### Added

- The board's light table (protocol v1.1) is read. Targets were found by
  writing to the board. The stream rate follows the board's reported render
  rate, and every light of a control is lit where the board shows a control
  owns more than one.
- An `index` key in profiles (protocol v1.2) picks one light of a control.
  `{ "button": "UP", "index": 1 }` is the second Up button on a layout with two.
- The white channel (protocol v1.3), through an eight-digit `RRGGBBWW` colour
  on a GRBW or RGBW chain. The board's per-entry outcome mask is read, so a light
  that has moved is noticed and the light table read again.
- Extended control names `A3`, `A4` and `E1`-`E12`, on boards whose firmware
  reports them.
- `--force`, to run against a protocol major version this bridge does not
  support. Unsupported, and for testing only.
- Hardware checks in `tests/`: a read-only probe of what a board reports, a
  functional lights check, a staging-order check, and a driver that runs the
  whole program against a fake Spice API. Each adapts to whatever board is
  attached.
- `tests/README.md`, explaining what every test file is for and when to use it.

### Changed

- Capabilities are negotiated once at connect and then kept. Call sites ask
  what the board can do, and compare no version numbers.
- A board reporting a newer minor version than this bridge knows is driven as
  the newest it knows. It was refused.
- A board reporting a different major version is refused, with `--force` to
  override.
- Target discovery sends no writes on a board that publishes a light table.
- The vendored protocol client grew from 314 to 1046 lines, gaining the page 5
  light table, the full page 1 and page 2 decodes, and the `SET_RANGE_RGBW`,
  `SET_LIGHT` and `SET_LIGHT_RGBW` commands.

### Fixed

- A board reporting protocol major version 2 or higher was accepted and then
  driven with v1.0 assumptions. The version check was a lower bound, so anything
  newer than v1.0 passed it.
- The staged frame was not cleared at startup on any board with a light table,
  which is every board from v1.1 onward. Pixels left staged by a previous
  session were published again by every frame and never overwritten.
- A dropped or refused reply to the bridge's own housekeeping ended the run. The
  run now survives one to the five-second LED-map poll, the keepalive and the
  per-light staging receipts. A board that has gone away still ends the run.
- Raw ranges were bounded by the firmware's buffer size. A profile written for
  a larger board staged past the board's last LED without a message and lit
  nothing there. Such a range is reported at connect.
- A profile that stopped fitting the board mid-session ended the run. The
  entries that no longer fit are held back and named.
- Whether a light uses the white channel no longer depends on the order entries
  are listed in the profile.
- Several help strings, docstrings and documented defaults described behaviour
  the code did not have.

### Notes

Each protocol version was verified against a Haute42 COSMOX M Ultra Gen 2 by
flashing that firmware and running the same checks: negotiation and refusal at
every version, the light table, expansion by raw range on v1.1 and by ordinal
from v1.2, the `index` syntax end to end, the outcome mask zero-filled on real
v1.2 firmware and populated on v1.3, and the whole program run from its own entry
point at 40 fps with no unacknowledged commits.

The white channel is covered by tests only. The reference board's chain is GRB,
so it has no white emitter to drive.

## [0.1.0] - 2026-08-12

First tagged release. Polls spice2x's cabinet lighting API, maps named lights to
controls through a JSON profile, and streams frames to a GP2040-CE board over the
Host Lighting Protocol. Profiles name controls. The firmware resolves them
against each board's own LED map, so one profile works across layouts.

[hostlighting]: https://github.com/djGLiTCH/gp2040ce-hostlighting
[Unreleased]: https://github.com/djGLiTCH/hlp-spice2x/compare/v1.3.2...HEAD
[1.3.2]: https://github.com/djGLiTCH/hlp-spice2x/compare/v1.3.1...v1.3.2
[1.3.1]: https://github.com/djGLiTCH/hlp-spice2x/compare/v1.3.0...v1.3.1
[1.3.0]: https://github.com/djGLiTCH/hlp-spice2x/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/djGLiTCH/hlp-spice2x/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/djGLiTCH/hlp-spice2x/compare/v1.0.2...v1.1.0
[1.0.2]: https://github.com/djGLiTCH/hlp-spice2x/compare/v1.0.1...v1.0.2
[1.0.1]: https://github.com/djGLiTCH/hlp-spice2x/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/djGLiTCH/hlp-spice2x/compare/v0.9.2...v1.0.0
[0.9.2]: https://github.com/djGLiTCH/hlp-spice2x/compare/v0.9.1...v0.9.2
[0.9.1]: https://github.com/djGLiTCH/hlp-spice2x/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/djGLiTCH/hlp-spice2x/compare/v0.8.1...v0.9.0
[0.8.1]: https://github.com/djGLiTCH/hlp-spice2x/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/djGLiTCH/hlp-spice2x/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/djGLiTCH/hlp-spice2x/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/djGLiTCH/hlp-spice2x/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/djGLiTCH/hlp-spice2x/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/djGLiTCH/hlp-spice2x/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/djGLiTCH/hlp-spice2x/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/djGLiTCH/hlp-spice2x/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/djGLiTCH/hlp-spice2x/releases/tag/v0.1.0
