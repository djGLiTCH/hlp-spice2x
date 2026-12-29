# hlp-spice2x (spice2x to GP2040-CE Host Lighting bridge)
# Filename: test_cli.py
# Folder: tests
# https://github.com/djGLiTCH/hlp-spice2x
# SPDX-FileCopyrightText: (C) 2026 Jacob Simpson (DJ GLiTCH)
# SPDX-License-Identifier: GPL-3.0-or-later
# See LICENSES/GPL-3.0-or-later.txt at the repository root.

"""Test the command line surface.

These exercise the wiring between arguments and behaviour, which is otherwise
only covered by running the tool by hand.
"""
import json
import logging
from importlib import metadata

import pytest
from gp2040ce_hostlighting.testing import attach

from hlp_spice2x import __version__
from hlp_spice2x.__main__ import COPYRIGHT, main

from .boards import Board
from .stub_server import StubServer


@pytest.fixture
def server():
    """Serve a stub for one test."""
    stub = StubServer()
    yield stub
    stub.stop()


def profile_file(tmp_path, lights=None):
    """Write a usable profile and return its path."""
    path = tmp_path / 'p.json'
    path.write_text(json.dumps({'lights': lights or {
        'P1 Button 1': {'button': 'B1', 'colour': 'FF0000'}}}), encoding='utf-8')
    return str(path)


def test_zero_fps_is_rejected(tmp_path):
    """Test that --fps 0 is refused."""
    with pytest.raises(SystemExit) as caught:
        main(['--profile', profile_file(tmp_path), '--fps', '0'])
    assert caught.value.code == 2


@pytest.mark.parametrize('timeout', ['99', '10001'])
def test_out_of_range_timeout_is_rejected(tmp_path, timeout):
    """Test that a timeout outside the range the firmware clamps to is refused."""
    with pytest.raises(SystemExit) as caught:
        main(['--profile', profile_file(tmp_path), '--timeout', timeout])
    assert caught.value.code == 2


def test_profile_is_required():
    """Test that running the bridge without a profile is refused."""
    with pytest.raises(SystemExit) as caught:
        main([])
    assert caught.value.code == 2


@pytest.mark.parametrize('option', ['-v', '--version'])
def test_version_names_the_bridge_the_library_and_the_copyright(option, capsys):
    """Test that --version names both versions and ends with the copyright, as the library's commands do."""
    with pytest.raises(SystemExit) as caught:
        main([option])
    assert caught.value.code == 0
    out = capsys.readouterr().out
    library = metadata.version('gp2040ce-hostlighting')
    assert out.startswith(f"hlp-spice2x {__version__} (gp2040ce-hostlighting {library}, Python ")
    assert out.rstrip().endswith(f"{COPYRIGHT}.")


def test_list_lights(server, capsys):
    """Test that --list-lights prints each light and its state."""
    assert main(['--port', str(server.port), '--list-lights']) == 0
    out = capsys.readouterr().out
    assert '5 lights:' in out
    assert 'P1 Button 1' in out


def test_write_profile_creates_a_skeleton(server, tmp_path, capsys):
    """Test that --write-profile lists every light with an empty control."""
    path = tmp_path / 'new.json'
    assert main(['--port', str(server.port), '--write-profile', str(path)]) == 0
    written = json.loads(path.read_text(encoding='utf-8'))
    assert set(written['lights']) == {'P1 Button 1', 'P1 Button 2', 'P1 Button 3',
                                      'Neon Left', 'Unmapped Spot'}
    assert all(entry['button'] == '' for entry in written['lights'].values())
    assert 'wrote' in capsys.readouterr().out


FIXTURE_LIGHTS = [['Woofer R', 1.0, True], ['Woofer G', 0.5, True], ['Woofer B', 0.0, True],
                  ['FX R', 0.25, True]]


def test_list_lights_shows_a_fixture_by_its_channels(capsys):
    """Test that --list-lights groups a fixture's lights as the skeleton will, and leaves FX R alone."""
    stub = StubServer(lights=FIXTURE_LIGHTS)
    try:
        assert main(['--port', str(stub.port), '--list-lights']) == 0
    finally:
        stub.stop()
    out = capsys.readouterr().out
    assert '4 lights, 3 of them in 1 fixture:' in out
    assert '   0.25  FX R' in out
    assert '  R 1.00  G 0.50  B 0.00  Woofer' in out
    assert 'Woofer R' not in out


def test_write_profile_says_how_many_fixtures_it_grouped(tmp_path, capsys):
    """Test that --write-profile reports the fixtures and points at the profile format."""
    path = tmp_path / 'new.json'
    stub = StubServer(lights=FIXTURE_LIGHTS)
    try:
        assert main(['--port', str(stub.port), '--write-profile', str(path)]) == 0
    finally:
        stub.stop()
    out = capsys.readouterr().out
    assert f"wrote {path} with 4 lights, 3 of them in 1 fixture" in out
    assert 'profiles/README.md' in out
    assert set(json.loads(path.read_text(encoding='utf-8'))['lights']) == {'Woofer', 'FX R'}


def test_write_profile_refuses_to_overwrite(server, tmp_path, capsys):
    """Test that an existing file is not clobbered."""
    path = tmp_path / 'new.json'
    path.write_text('{}', encoding='utf-8')
    assert main(['--port', str(server.port), '--write-profile', str(path)]) == 1
    assert 'already exists' in capsys.readouterr().err


def test_unreachable_spice2x_names_spice2x(tmp_path, capsys):
    """Test that failing to connect blames spice2x, with the port in the message."""
    assert main(['--port', '9', '--profile', profile_file(tmp_path)]) == 1
    err = capsys.readouterr().err
    assert 'could not reach spice2x' in err and ':9' in err


def test_a_bad_profile_is_reported_before_connecting(tmp_path, capsys):
    """Test that a profile error wins over an unreachable server.

    The profile is the thing the user can fix, so it should be what they are
    told about even when the port is also wrong.
    """
    path = profile_file(tmp_path, {'X': {'button': 'N' * 41}})
    assert main(['--port', '9', '--profile', path]) == 1
    err = capsys.readouterr().err
    assert "is not a name a board can give" in err
    assert 'could not reach' not in err


def test_dry_run_prints_frames_and_needs_no_board(server, tmp_path, capsys):
    """Test that --dry-run resolves frames without opening a HID device."""
    path = profile_file(tmp_path)
    stub = server

    # let the loop run briefly, then drop the connection to end it
    import threading
    import time
    threading.Thread(target=lambda: (time.sleep(0.4), stub.stop()), daemon=True).start()
    assert main(['--port', str(stub.port), '--profile', path, '--dry-run', '--fps', '20']) == 0
    out = capsys.readouterr().out
    assert 'frame:' in out and 'B1=#FF0000' in out


def test_list_boards_names_each_board_and_needs_no_game(monkeypatch, capsys):
    """Test that --list-boards prints each board and exits without contacting spice2x."""
    def no_game(*args):
        raise AssertionError("--list-boards contacted spice2x")

    monkeypatch.setattr('hlp_spice2x.__main__.SpiceConnection', no_game)
    attach(monkeypatch,
           Board(board_id='433031323334352E', label='Haute42 COSMOX M Ultra', firmware='v0.8.0'),
           Board(board_id='433035343332312E', label='Haute42 COSMOX', firmware='v0.8.0'))
    assert main(['--list-boards']) == 0
    out = capsys.readouterr().out
    assert '433031323334352E  Haute42 COSMOX M Ultra  HLP v1.0  v0.8.0' in out
    assert '433035343332312E  Haute42 COSMOX          HLP v1.0  v0.8.0' in out
    assert '--board-id' in out
    assert 'refuses' not in out


def test_list_boards_says_when_a_board_speaks_another_major(monkeypatch, capsys):
    """Test that a board on another major beside a v1.0 one is mentioned, since it is not listed."""
    attach(monkeypatch, Board(), other_majors=[0x0002])
    assert main(['--list-boards']) == 0
    out = capsys.readouterr().out
    assert '1 board(s):' in out
    assert '1 Host Lighting interface(s) found on another protocol major' in out
    assert "Update the board's firmware or hlp-spice2x" in out and 'OpenStickCommunity/GP2040-CE/releases' in out


def test_list_boards_with_only_another_major_says_what_to_update(monkeypatch, capsys):
    """Test that a lone board on another major is reported as found, with what to update."""
    attach(monkeypatch, other_majors=[0x0002])
    assert main(['--list-boards']) == 1
    err = capsys.readouterr().err
    assert err.startswith('1 Host Lighting interface(s) found on another protocol major')
    assert "Update the board's firmware or hlp-spice2x" in err and 'no Host Lighting interface found' not in err


def test_list_boards_with_none_attached_points_at_the_firmware(monkeypatch, capsys):
    """Test that an empty listing fails and mentions where to get firmware."""
    attach(monkeypatch)
    assert main(['--list-boards']) == 1
    err = capsys.readouterr().err
    assert 'OpenStickCommunity/GP2040-CE/releases' in err


def test_list_boards_with_only_a_refused_board_says_it_was_found(monkeypatch, capsys, caplog):
    """Test that a refused board is counted and its version logged, and no board is reported missing."""
    attach(monkeypatch, Board(version=(0, 9)))
    assert main(['--list-boards']) == 1
    err = capsys.readouterr().err
    assert '1 Host Lighting interface(s) found, but none this version works with' in err
    assert 'OpenStickCommunity/GP2040-CE/releases' in err
    assert 'no Host Lighting interface found' not in err
    assert 'speaks protocol 0.9' in caplog.text and "Update the board's firmware" in caplog.text


def test_the_bridge_runs_from_the_command_line_against_a_board(server, tmp_path, monkeypatch, capsys):
    """Test the whole path from the arguments to giving the claim up."""
    board = Board()
    attach(monkeypatch, board)
    stub = server

    import threading
    import time
    threading.Thread(target=lambda: (time.sleep(0.4), stub.stop()), daemon=True).start()
    assert main(['--port', str(stub.port), '--profile', profile_file(tmp_path), '--overlay',
                 '--timeout', '3000']) == 0
    out = capsys.readouterr().out
    assert 'takeover: overlay, 3000 ms keepalive' in out
    assert 'claim given up, on-board animations restored' in out
    assert board.frames and board.frames[0] == {4: (255, 0, 0)}
    assert board.holder_token == 0 and board.closed


@pytest.mark.parametrize('options, levels', [([], {0: 255}), (['--no-reactive-leds'], {})])
def test_the_reactive_leds_follow_the_game_unless_told_not_to(server, tmp_path, monkeypatch, options, levels):
    """Test that the command line lights the reactive LEDs by default, and leaves them alone when asked."""
    board = Board(reactive_leds=[(15, 'B1')])
    attach(monkeypatch, board)
    stub = server

    import threading
    import time
    threading.Thread(target=lambda: (time.sleep(0.4), stub.stop()), daemon=True).start()
    assert main(['--port', str(stub.port), '--profile', profile_file(tmp_path), *options]) == 0
    assert board.frames[0] == {4: (255, 0, 0)}
    assert (board.level_frames[0] if board.level_frames else {}) == levels


def test_debug_logs_the_reports_and_shows_each_reported_line_once(server, tmp_path, monkeypatch, capsys):
    """Test that -d logs each report in hex to stderr and leaves the lines the bridge reports out of the log."""
    board = Board()
    attach(monkeypatch, board)
    stub = server
    handlers, level = list(logging.root.handlers), logging.root.level

    import threading
    import time
    threading.Thread(target=lambda: (time.sleep(0.4), stub.stop()), daemon=True).start()
    try:
        assert main(['-d', '--port', str(stub.port), '--profile', profile_file(tmp_path)]) == 0
    finally:
        for handler in set(logging.root.handlers) - set(handlers):
            logging.root.removeHandler(handler)
        logging.root.setLevel(level)
    captured = capsys.readouterr()
    assert 'DEBUG [gp2040ce_hostlighting.trace] > ' in captured.err
    assert 'DEBUG [gp2040ce_hostlighting.trace] < ' in captured.err
    assert 'claim given up, on-board animations restored' in captured.out
    assert 'claim given up' not in captured.err


def test_a_board_held_by_another_application_is_an_error_naming_it(server, tmp_path, monkeypatch,
                                                                   capsys):
    """Test that the run stops with status 1 and the holder's name, and closes the board."""
    board = Board()
    board.take_over(name=b'MESH')
    attach(monkeypatch, board)
    assert main(['--port', str(server.port), '--profile', profile_file(tmp_path)]) == 1
    assert "'MESH' holds this board's lights" in capsys.readouterr().err
    assert board.closed and board.holder_token != 0
