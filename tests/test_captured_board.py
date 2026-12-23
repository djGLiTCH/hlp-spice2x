# hlp-spice2x (spice2x to GP2040-CE Host Lighting bridge)
# Filename: test_captured_board.py
# Folder: tests
# https://github.com/djGLiTCH/hlp-spice2x
# SPDX-FileCopyrightText: (C) 2026 Jacob Simpson (DJ GLiTCH)
# SPDX-License-Identifier: GPL-3.0-or-later
# See LICENSES/GPL-3.0-or-later.txt at the repository root.

"""Test the bridge and the hardware checks against a capture of a real board.

gp2040ce-hostlighting ships a capture of a Haute42 COSMOX M Ultra Gen 2 on
HLP v1.0. It holds the board's HELLO, page 0's strings and every page it
lists. A model board loaded from it answers as that board did.

The capture has two reactive LEDs, on GP15 for B1 and GP22 for B2. They were
added to the board's settings only to test the reactive LED feature, and no
LEDs are wired to either pin. A stock M Ultra Gen 2 has no reactive LEDs, so
a capture of one lists none.

The other tests describe the M Ultra by hand in boards.py. These tests also
show that the board described by hand is driven as the captured one is.
"""
from gp2040ce_hostlighting import protocol as hl
from gp2040ce_hostlighting.testing import HAUTE42_COSMOX_M_ULTRA_GEN2, ModelBoard, attach, fake_device

from hlp_spice2x import bridge, hlp

from . import hardware_lights, hardware_probe
from .boards import M_ULTRA_CONTROLS, M_ULTRA_LIGHTS, Board, OneShotConnection, on_clock

T = hlp.CONTROL_TARGETS
# the LEDs the captured board gives each control it lights
CAPTURED_LEDS = {'LEFT': [0], 'DOWN': [1], 'RIGHT': [2], 'UP': [3, 12], 'B3': [4], 'B4': [5], 'R1': [6],
                 'L1': [7], 'B1': [8], 'B2': [9], 'R2': [10], 'L2': [11], 'L3': [13, 15], 'R3': [14],
                 'CASE': list(range(16, 46))}
# every short name in its own colour, so a frame shows which control reached which LED
EVERY_NAME = {name.lower(): (('button', target), (number + 1, 2 * number, 255 - number))
              for number, (name, target) in enumerate(T.items())}


def captured():
    """Load the captured board."""
    return ModelBoard.from_capture(HAUTE42_COSMOX_M_ULTRA_GEN2)


def run_against(board, profile=EVERY_NAME) -> list:
    """Run the bridge for one poll against a board, every light of the profile on, and return its lines."""
    lines = []
    bridge.run(OneShotConnection({name: 1.0 for name in profile}), profile, device=fake_device(board),
               report=lines.append)
    return lines


def colour_of(name) -> tuple:
    """Give the colour EVERY_NAME maps a short name to."""
    return EVERY_NAME[name.lower()][1]


def test_the_board_is_reported_as_it_reports_itself():
    """Test the startup lines for the captured board: its label, firmware, lights, reactive LEDs and chain."""
    lines = run_against(captured())
    assert 'board: Haute42|COSMOX M Ultra Gen 2 (v0.8.0-Beta2-27-ge15035d)' in lines
    assert ('board speaks HLP v1.0: 46 lights on 46 LEDs, 2 reactive LEDs, renders at 40 Hz, '
            'GRB chain (white channel: no), state changes by event') in lines
    assert "streaming at 40 fps (matching the board's render rate)" in lines


def test_each_control_lights_the_leds_the_board_gives_it():
    """Test that every control name and the case strip reach the LEDs the captured Lights page gives them."""
    board = captured()
    run_against(board)
    assert board.frames[-1] == {led: colour_of(name) for name, leds in CAPTURED_LEDS.items() for led in leds}


def test_the_controls_the_board_lacks_or_cannot_light_are_named():
    """Test the warnings for controls the captured board does not have, or has with no LED."""
    lines = run_against(captured())
    assert ('warning: 14 mapped control(s) are not on this board: '
            'A3, A4, E1, E2, E3, E4, E5, E6, E7, E8, E9, E10, E11, E12') in lines
    assert ('warning: 9 mapped control(s) have no LED to light on this board: '
            'S1, S2, A1, A2, TURBO, PLED1, PLED2, PLED3, PLED4') in lines
    assert 'controls the board gives more than one light, all of which will be lit: L3, Up' in lines


def test_b1_and_b2_light_the_reactive_leds_added_for_testing():
    """Test that B1 and B2 stage the two reactive LEDs added for testing, each at its colour's brightest channel."""
    board = captured()
    lines = run_against(board)
    assert board.level_frames[-1] == {0: max(colour_of('B1')), 1: max(colour_of('B2'))}
    assert 'reactive LEDs light with these mapped controls: B1, B2' in lines


def test_the_m_ultra_described_by_hand_is_driven_as_the_capture_is():
    """Test that the board in boards.py gets the same frames, levels and lines, apart from its name and timing."""
    by_hand = Board(lights=M_ULTRA_LIGHTS, controls=M_ULTRA_CONTROLS, reactive_leds=[(15, 'B1'), (22, 'B2')])
    board = captured()

    def compared(lines):
        return [line for line in lines if not line.startswith('board: ') and '/s published' not in line]

    assert compared(run_against(by_hand)) == compared(run_against(board))
    assert by_hand.frames == board.frames and by_hand.level_frames == board.level_frames


def test_the_probe_finds_the_captured_board_coherent(monkeypatch, capsys):
    """Test that the probe passes the captured board, and sends it only HELLO and GET_PAGE."""
    board = captured()
    attach(monkeypatch, board)
    assert hardware_probe.main(['']) == 0
    out = capsys.readouterr().out
    assert f'HELLO: protocol 1.0, board ID {board.board_id.hex().upper()}, reply queue limit 16' in out
    assert 'the bridge needs     nothing this board lacks' in out
    assert 'page 0, identity: Haute42|COSMOX M Ultra Gen 2 (v0.8.0-Beta2-27-ge15035d)' in out
    assert 'controls             21 (16 lit, 5 unlit)' in out
    assert '#0   GP15  B1' in out and '#1   GP22  B2' in out
    assert 'short names          38 of 38 on this firmware' in out
    assert 'MISMATCH' not in out
    assert {request[0] for request in board.requests} == {hl.CMD_HELLO, hl.CMD_GET_PAGE}


def test_the_lights_check_runs_every_phase_on_the_captured_board(monkeypatch, capsys):
    """Test the lights check end to end against the captured board, on a clock that does not wait."""
    board = captured()
    attach(monkeypatch, board)
    on_clock(monkeypatch, board)
    monkeypatch.setattr(hardware_lights, 'time', hardware_lights.bridge.time)
    assert hardware_lights.main(['']) == 0
    out = capsys.readouterr().out
    assert all(f"PHASE {number}:" in out for number in range(1, 12))
    assert 'SKIPPED' not in out and 'FAIL' not in out
    assert '0 protocol-level failure(s)' in out
    assert 'claim given up, on-board animations restored' in out
    assert board.holder_token == 0 and not board.opened
