# hlp-spice2x (spice2x to GP2040-CE Host Lighting bridge)
# Filename: __main__.py
# Folder: hlp_spice2x
# https://github.com/djGLiTCH/hlp-spice2x
# SPDX-FileCopyrightText: (C) 2026 Jacob Simpson (DJ GLiTCH)
# SPDX-License-Identifier: GPL-3.0-or-later
# See LICENSES/GPL-3.0-or-later.txt at the repository root.

"""Command line entry point."""
import argparse
import logging
import sys
from importlib import metadata

from gp2040ce_hostlighting.protocol import HostLightingError, find_other_majors

from . import __version__, bridge, hlp, profile as profile_module
from .spiceapi import SpiceApiError, SpiceConnection

COPYRIGHT = "Copyright (C) 2026 Jacob Simpson (DJ GLiTCH), GPL-3.0-or-later"
# the debug log's format, the one gp2040ce-hostlighting's commands use
LOG_FORMAT = '%(asctime)s %(levelname)8s [%(name)s] %(message)s'
# where an installed copy points for the profile format, since it carries no docs
PROFILES_README = 'https://github.com/djGLiTCH/hlp-spice2x/blob/main/profiles/README.md'


def version_text() -> str:
    """Name the bridge's version and the gp2040ce-hostlighting and Python it runs on, then the copyright."""
    try:
        library = metadata.version('gp2040ce-hostlighting')
    except metadata.PackageNotFoundError:
        library = 'unknown'
    return f"hlp-spice2x {__version__} (gp2040ce-hostlighting {library}, Python {sys.version}). {COPYRIGHT}."


def start_debug_log() -> None:
    """Send the log to stderr at DEBUG, the library's reports in hex included.

    The lines the bridge reports itself are left out, so that each shows once.
    """
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    handler.addFilter(bridge.not_reported)
    logging.root.addHandler(handler)
    logging.root.setLevel(logging.DEBUG)


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    parser = argparse.ArgumentParser(
        prog='hlp-spice2x',
        description="Bridge spice2x cabinet lighting onto a GP2040-CE board.")
    parser.add_argument('-v', '--version', action='version', version=version_text(),
                        help="show version information and exit")
    parser.add_argument('-d', '--debug', action='store_true', help="enable debug logging")
    parser.add_argument("--host", default="127.0.0.1", help="spice2x API host (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=1337,
                        help="the port passed to spice2x's -api (default 1337, the usual choice, since "
                             "spice2x has no default)")
    parser.add_argument("--password", default="", help="spice2x API password, if -apipass was used")
    parser.add_argument("--profile", help="JSON profile mapping light names to controls")
    parser.add_argument("--list-lights", action="store_true",
                        help="print the lights spice2x reports and exit")
    parser.add_argument("--write-profile", metavar="FILE",
                        help="write a skeleton profile from the running game and exit")
    parser.add_argument("--list-boards", action="store_true",
                        help="list the attached boards and exit, taking none of them over")
    parser.add_argument("--board-id", default="",
                        help="hex prefix of the factory board ID, to select one of several connected boards")
    parser.add_argument("--fps", type=float,
                        help="poll rate (default: the board's own render rate, capped at 120)")
    parser.add_argument("--timeout", type=int, default=2000,
                        help="keepalive timeout in ms (default 2000)")
    parser.add_argument("--overlay", action="store_true",
                        help="overlay onto the board's animations instead of taking the whole frame")
    parser.add_argument("--full-brightness", action="store_true",
                        help="render at the colours the game asks for, ignoring the board's "
                             "brightness setting (useful when the board is configured dim)")
    parser.add_argument("--no-reactive-leds", dest="reactive_leds", action="store_false",
                        help="leave the reactive LEDs to react to their buttons, instead of lighting "
                             "them with the mapped controls")
    parser.add_argument("--dry-run", action="store_true",
                        help="print frames instead of driving a board")
    parser.add_argument("--force", action="store_true",
                        help="take the board's lights over from another application that "
                             "holds them, instead of stopping")
    return parser


def main(argv=None) -> int:
    """Run the tool.

    :param argv: argument list, or None to read sys.argv
    :return: process exit status
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.fps is not None and args.fps <= 0:
        parser.error("--fps must be greater than zero")
    # the firmware clamps the timeout to this range, so a value outside it is refused here
    if not 100 <= args.timeout <= 10000:
        parser.error("--timeout must be between 100 and 10000 ms")
    if args.debug:
        start_debug_log()

    try:
        if args.list_boards:
            return list_boards()
        if args.list_lights or args.write_profile:
            return inspect(args)
        if not args.profile:
            parser.error("--profile is required (build one with --write-profile)")
        return run_bridge(args)
    except (HostLightingError, profile_module.ProfileError, SpiceApiError) as error:
        print(error, file=sys.stderr)
        return 1
    except OSError as error:
        # An OSError here can come from the socket or from hidapi, so it is
        # attributed to neither.
        print(f"error: {error}", file=sys.stderr)
        return 1


def list_boards() -> int:
    """Handle --list-boards, which needs no game and takes no board over."""
    boards = hlp.describe_boards()
    if not boards:
        print(hlp.no_board(), file=sys.stderr)
        return 1
    width = max(len(board['label']) for board in boards)
    print(f"{len(boards)} board(s):")
    for board in boards:
        major, minor = board['version']
        print(f"  {board['board_id']}  {board['label']:{width}}  HLP v{major}.{minor}  "
              f"{board['firmware']}")
    if len(boards) > 1:
        print("pick one with --board-id and the start of its ID")
    note = hlp.other_majors_note(find_other_majors())
    if note:
        print(note)
    return 0


def inspect(args) -> int:
    """Handle --list-lights and --write-profile, which need no board."""
    connection = SpiceConnection(args.host, args.port, args.password)
    try:
        states = connection.lights_read()
        if not states:
            print("spice2x reported no lights. A game must be running.", file=sys.stderr)
            return 1
        if args.write_profile:
            fixtures = profile_module.write_skeleton(args.write_profile, states)
            print(f"wrote {args.write_profile} with {len(states)} lights{grouping(fixtures)}")
            print("fill in each 'button' with a control name, such as B1 or UP, and leave it")
            print("empty to ignore a light. A fixture's one 'button' maps all of its lights.")
            print(f"The names a profile can use are listed at {PROFILES_README}")
        else:
            list_lights(states)
    finally:
        connection.close()
    return 0


def grouping(fixtures) -> str:
    """Describe how many lights the fixtures hold, as a clause to follow a count of lights."""
    if not fixtures:
        return ''
    grouped = sum(len(members) for members in fixtures.values())
    return f", {grouped} of them in {len(fixtures)} fixture{'s' if len(fixtures) != 1 else ''}"


def list_lights(states) -> None:
    """Print each light and its state, and each fixture with the state of each channel.

    :param states: mapping of light name to state, from the game
    """
    fixtures = profile_module.find_fixtures(states)
    grouped = {light for members in fixtures.values() for light in members.values()}
    print(f"{len(states)} lights{grouping(fixtures)}:")
    for name, state in sorted(states.items()):
        if name not in grouped:
            print(f"  {state:5.2f}  {name}")
    if fixtures:
        print(f"{len(fixtures)} fixture{'s' if len(fixtures) != 1 else ''}, each light's state by channel:")
        # a fixture without a W leaves its column blank, so the names line up
        width = max(len(members) for members in fixtures.values())
        for name, members in sorted(fixtures.items()):
            channels = '  '.join(f"{letter} {states[light]:4.2f}" for letter, light in members.items())
            print(f"  {channels:{width * 8 - 2}}  {name}")


def run_bridge(args) -> int:
    """Open the connections and run the bridge loop."""
    profile, warnings = profile_module.load(args.profile)
    for warning in warnings:
        print(f"warning: {warning}")

    connection = SpiceConnection(args.host, args.port, args.password)
    try:
        device = None if args.dry_run else hlp.open_device(args.board_id)
    except BaseException:
        connection.close()
        raise

    try:
        bridge.run(connection, profile, device=device, fps=args.fps, timeout_ms=args.timeout,
                   overlay=args.overlay, full_brightness=args.full_brightness,
                   force=args.force, reopen=hlp.find_board, reactive_leds=args.reactive_leds)
    finally:
        # the run gives its claim on the lights up itself, which restores the animations
        if device is not None:
            device.close()
        connection.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
