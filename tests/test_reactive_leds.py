# hlp-spice2x (spice2x to GP2040-CE Host Lighting bridge)
# Filename: test_reactive_leds.py
# Folder: tests
# https://github.com/djGLiTCH/hlp-spice2x
# SPDX-FileCopyrightText: (C) 2026 Jacob Simpson (DJ GLiTCH)
# SPDX-License-Identifier: GPL-3.0-or-later
# See LICENSES/GPL-3.0-or-later.txt at the repository root.

"""Test how a frame reaches a board's reactive LEDs.

A board lists its reactive LEDs on page 14, and STAGE reaches them by reactive
LED action. A control name stages the reactive LEDs of its action with its
lights, each at the colour's brightest channel. A reactive LED that no control
name reaches is left to react to its button. A board without reactive LEDs is
sent nothing for them, and neither is any board with --no-reactive-leds.

The fake board records the level each reactive LED shows in each frame.
"""
import pytest
from gp2040ce_hostlighting import protocol as hl
from gp2040ce_hostlighting.testing import HELLO_ADDRESSING_MODES, HELLO_PAGES, reactive_led_record

from hlp_spice2x import bridge, hlp

from .boards import M_ULTRA_CONTROLS, M_ULTRA_LIGHTS, Board, OneShotConnection, ScriptedConnection, on_clock

T = hlp.CONTROL_TARGETS
RED = (255, 0, 0)
DIM_GREEN = (0, 100, 40)
B1, B2 = T['B1'], T['B2']
# the reactive LEDs of the M Ultra's test build, as (pin, control)
TEST_LEDS = [(15, 'B1'), (22, 'B2')]


def m_ultra(**kwargs):
    """Build the reference board, by default with two reactive LEDs."""
    kwargs.setdefault('reactive_leds', TEST_LEDS)
    return Board(lights=M_ULTRA_LIGHTS, controls=M_ULTRA_CONTROLS, **kwargs)


def run_against(board, profile, states=None, **kwargs):
    """Run the bridge for one poll against a board and return what it reported."""
    lines = []
    bridge.run(OneShotConnection(states or {name: 1.0 for name in profile}), profile, device=board.open(),
               report=lines.append, **kwargs)
    return '\n'.join(lines)


def levels(board) -> dict:
    """Give the reactive LED levels of the frame the board published last, or nothing before the first."""
    return board.level_frames[-1] if board.level_frames else {}


def reactive_requests(board) -> list:
    """List the STAGE and UNSTAGE requests addressed by reactive LED or reactive LED action."""
    return [request for request in board.sent(hl.CMD_STAGE) + board.sent(hl.CMD_UNSTAGE)
            if request[3] & 0x0F in (hl.ADDRESSING_REACTIVE_LED, hl.ADDRESSING_REACTIVE_LED_ACTION)]


def test_a_control_name_lights_its_reactive_led_at_the_brightest_channel():
    """Test that B1 and B2 each light their reactive LED, at the highest of the colour's channels."""
    board = m_ultra()
    run_against(board, {'b1': (('button', B1), RED), 'b2': (('button', B2), DIM_GREEN)})
    assert levels(board) == {0: 255, 1: 100}


def test_the_lights_are_staged_as_before_alongside_the_reactive_leds():
    """Test that staging the reactive LEDs changes nothing the RGB lights show."""
    board = m_ultra()
    run_against(board, {'b1': (('button', B1), RED)})
    assert board.frames[-1] == {8: RED}


def test_a_game_light_that_is_off_stages_its_reactive_led_off():
    """Test that a light the game turns off holds its reactive LED at 0, not back on its button."""
    board = m_ultra()
    run_against(board, {'b1': (('button', B1), RED)}, states={'b1': 0.0})
    assert levels(board) == {0: 0}


def test_a_reactive_led_no_mapped_control_reaches_keeps_reacting():
    """Test that the reactive LED of a control the profile leaves out is not staged."""
    board = m_ultra()
    text = run_against(board, {'b1': (('button', B1), RED)})
    assert levels(board) == {0: 255}
    assert "reactive LEDs light with these mapped controls: B1" in text
    assert "1 reactive LED(s) are not lit by this profile and react to their buttons: GP22 (B2)" in text


def test_the_startup_line_counts_the_reactive_leds():
    """Test that a board's reactive LEDs are counted on the startup line."""
    text = run_against(m_ultra(), {'b1': (('button', B1), RED)})
    assert "board speaks HLP v1.0: 46 lights on 46 LEDs, 2 reactive LEDs, renders at 40 Hz" in text


def test_one_light_or_a_kind_does_not_reach_the_reactive_leds():
    """Test that only a control name stages reactive LEDs, not an index into its lights or a kind."""
    board = m_ultra()
    run_against(board, {'b1': (('light', B1, 0), RED), 'case': (('button', T['CASE']), RED)})
    assert levels(board) == {}
    assert not reactive_requests(board)


def test_a_control_with_only_a_reactive_led_is_lit_and_not_warned_about():
    """Test that a control wired with no RGB light but a reactive LED lights it, without the no-LED warning."""
    board = Board(lights=[('B1', 0)], controls=[(2, 5), (3, 6)], reactive_leds=[(22, 'B2')])
    text = run_against(board, {'b2': (('button', B2), RED)})
    assert levels(board) == {0: 255}
    assert 'have no LED' not in text


def test_a_board_that_does_not_list_page_14_is_driven_without_it():
    """Test that the bridge decides from HELLO, and neither reads nor stages what a board does not list."""
    board = m_ultra(pages=HELLO_PAGES - {hl.PAGE_REACTIVE_LEDS},
                    addressing_modes=HELLO_ADDRESSING_MODES - {hl.ADDRESSING_REACTIVE_LED,
                                                               hl.ADDRESSING_REACTIVE_LED_ACTION})
    text = run_against(board, {'b1': (('button', B1), RED)})
    assert board.frames[-1] == {8: RED}
    assert not reactive_requests(board)
    assert not [request for request in board.sent(hl.CMD_GET_PAGE) if request[3] == hl.PAGE_REACTIVE_LEDS]
    assert "46 lights on 46 LEDs, renders at 40 Hz" in text
    assert 'reactive' not in text


def test_a_board_without_reactive_leds_is_sent_no_reports_for_them():
    """Test that a board without the add-on has nothing staged or reported for its empty page 14."""
    board = m_ultra(reactive_leds=[])
    text = run_against(board, {'b1': (('button', B1), RED)})
    assert not reactive_requests(board)
    assert 'reactive' not in text


def test_a_board_that_does_not_list_staging_by_reactive_led_action_is_not_staged():
    """Test that page 14 alone does not make the bridge stage reactive LEDs."""
    board = m_ultra(addressing_modes=set(range(8)))
    run_against(board, {'b1': (('button', B1), RED)})
    assert not reactive_requests(board)
    assert board.frames[-1] == {8: RED}


def test_one_reactive_led_is_counted_in_the_singular():
    """Test the startup line for a board with a single reactive LED."""
    text = run_against(m_ultra(reactive_leds=[(15, 'B1')]), {'b1': (('button', B1), RED)})
    assert "1 reactive LED, renders" in text


def test_the_option_leaves_the_reactive_leds_to_their_buttons():
    """Test that with the option only the RGB lights are staged, and the run reports it."""
    board = m_ultra()
    text = run_against(board, {'b1': (('button', B1), RED)}, reactive_leds=False)
    assert board.frames[-1] == {8: RED}
    assert levels(board) == {}
    assert not reactive_requests(board)
    assert "2 reactive LED(s) react to their buttons, as --no-reactive-leds is set" in text
    assert 'reactive LEDs light with' not in text and 'not lit by this profile' not in text


def test_the_option_says_nothing_on_a_board_without_reactive_leds():
    """Test that the option changes nothing the run reports where there is nothing to leave alone."""
    profile = {'b1': (('button', B1), RED)}
    text = run_against(m_ultra(reactive_leds=[]), profile, reactive_leds=False)
    assert 'reactive' not in text


def test_the_option_reports_a_control_with_only_a_reactive_led():
    """Test that a control the option leaves nothing to light for is reported as having no LED to light."""
    board = Board(lights=[('B1', 0)], controls=[(2, 5), (3, 6)], reactive_leds=[(22, 'B2')])
    text = run_against(board, {'b2': (('button', B2), RED)}, reactive_leds=False)
    assert '1 mapped control(s) have no LED to light on this board: B2' in text
    assert not reactive_requests(board)


def test_the_option_still_holds_when_the_board_returns(monkeypatch):
    """Test that a board that leaves and returns mid-run has its reactive LEDs left alone again."""
    monkeypatch.setattr(bridge, 'RECONNECT_SECONDS', 0.0)
    board = m_ultra()
    states, lines = {'b1': 1.0}, []

    def unplug():
        board.unplug()
        return states

    def replug():
        board.replug()
        return states

    on_clock(monkeypatch, board)
    bridge.run(ScriptedConnection(states, unplug, states, replug, states), {'b1': (('button', B1), RED)},
               device=board.open(), report=lines.append, fps=1000,
               reopen=lambda board_id: None if board.departed else board.open(), reactive_leds=False)
    text = '\n'.join(lines)
    assert text.count('board: ') == 2 and text.count('as --no-reactive-leds is set') == 2
    assert len(board.frames) == 2 and not reactive_requests(board)


@pytest.mark.parametrize('colour_format', [0, 2, 3])
@pytest.mark.parametrize('colour, level', [((255, 255, 255, 0), 255), ((255, 127, 127, 0), 255),
                                           ((90, 60, 60, 20), 90), ((0, 0, 0, 70), 70)])
def test_the_level_is_the_same_with_and_without_a_white_channel(colour_format, colour, level):
    """Test that the level is the colour's brightest channel, not that of the pixel converted for a white emitter."""
    board = m_ultra(colour_format=colour_format)
    run_against(board, {'b1': (('button', B1), colour)})
    assert levels(board) == {0: level}


def test_a_reactive_led_added_mid_run_is_lit_from_the_next_frame():
    """Test that a change of page 14 re-resolves the profile, so a new reactive LED is staged."""
    board = m_ultra(reactive_leds=[(15, 'B1')])
    profile = {'b1': (('button', B1), RED), 'b2': (('button', B2), DIM_GREEN)}
    states = {'b1': 1.0, 'b2': 1.0}

    def add_led():
        board.reactive_leds = board.reactive_leds + [reactive_led_record(22, B2[1])]
        board.reconfigure()
        return states

    lines = []
    with pytest.MonkeyPatch.context() as patch:
        on_clock(patch, board)
        bridge.run(ScriptedConnection(states, add_led, states, states), profile, device=board.open(),
                   report=lines.append, fps=1000)
    assert board.level_frames[0] == {0: 255}
    assert levels(board) == {0: 255, 1: 100}
    assert "board configuration changed, controls re-resolved" in '\n'.join(lines)
