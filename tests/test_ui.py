"""Unit tests for the text screens in ui.py.

input() is replaced with unittest.mock.patch so the tests can "type" answers,
and print() output is captured so the tests can check what was shown.
"""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from interface import ui


class FakePlanet:
    """A stand-in planet with only the attributes choose_planet needs."""

    def __init__(self, name, travel_cost=10, description="A test planet."):
        """Create a planet with a name, a fuel cost and a description."""
        self.name = name
        self.travel_cost = travel_cost
        self.description = description


class FakeShip:
    """A stand-in ship whose status() returns fixed numbers."""

    def __init__(self, credits=75):
        """Create a ship with some cargo and the given credits."""
        self.credits = credits

    def status(self):
        """Return stats in the same shape as Spaceship.status()."""
        return {
            "name": "Test", "fuel": 40, "max_fuel": 100,
            "energy": 100, "max_energy": 100, "hull": 0, "max_hull": 100,
            "cargo": {"water": 5}, "cargo_used": 5, "cargo_capacity": 50,
            "credits": self.credits,
        }


def run_quietly(function, *args):
    """Call function, hide what it prints, and return (result, printed text)."""
    output = io.StringIO()
    with redirect_stdout(output):
        result = function(*args)
    return result, output.getvalue()


class TestAskNumber(unittest.TestCase):
    """ask_number() must only ever return a valid whole number."""

    def test_valid_answer(self):
        """A number in range is returned straight away."""
        with patch("builtins.input", side_effect=["3"]):
            result, _ = run_quietly(ui.ask_number, "Pick", 1, 5)
        self.assertEqual(result, 3)

    def test_bad_answers_are_retried(self):
        """Letters, empty text, decimals, signs and out-of-range numbers are rejected."""
        answers = ["abc", "", "2.5", "-1", "9", "²", "4"]
        with patch("builtins.input", side_effect=answers) as fake_input:
            result, printed = run_quietly(ui.ask_number, "Pick", 1, 5)
        self.assertEqual(result, 4)
        self.assertEqual(fake_input.call_count, len(answers))
        self.assertEqual(printed.count("Please type a number"), len(answers) - 1)

    def test_spaces_are_ignored(self):
        """Spaces around the number do not matter."""
        with patch("builtins.input", side_effect=["  2  "]):
            result, _ = run_quietly(ui.ask_number, "Pick", 1, 5)
        self.assertEqual(result, 2)

    def test_edges_of_range(self):
        """Both ends of the range are allowed."""
        with patch("builtins.input", side_effect=["1", "5"]):
            first, _ = run_quietly(ui.ask_number, "Pick", 1, 5)
            last, _ = run_quietly(ui.ask_number, "Pick", 1, 5)
        self.assertEqual((first, last), (1, 5))

    def test_impossible_range(self):
        """A range with no valid numbers raises an error instead of looping forever."""
        with self.assertRaises(ValueError):
            ui.ask_number("Pick", 1, 0)


class TestBar(unittest.TestCase):
    """_bar() must always be the right width, whatever the value."""

    def test_full_half_and_empty(self):
        """Normal values fill the right share of the bar."""
        self.assertEqual(ui._bar(100, 100), "[##########]")
        self.assertEqual(ui._bar(50, 100), "[#####-----]")
        self.assertEqual(ui._bar(0, 100), "[----------]")

    def test_out_of_range_values_are_clamped(self):
        """Values below 0 or above the maximum stay inside the bar."""
        self.assertEqual(ui._bar(150, 100), "[##########]")
        self.assertEqual(ui._bar(-20, 100), "[----------]")

    def test_zero_maximum(self):
        """A maximum of 0 shows an empty bar instead of dividing by zero."""
        self.assertEqual(ui._bar(5, 0), "[----------]")


class TestMenus(unittest.TestCase):
    """show_menu() and choose_planet() return the player's choice."""

    def test_show_menu_returns_choice(self):
        """The number typed is returned."""
        with patch("builtins.input", side_effect=["2"]):
            result, printed = run_quietly(ui.show_menu, ["Travel", "Mine"])
        self.assertEqual(result, 2)
        self.assertIn("2. Mine", printed)

    def test_show_menu_empty(self):
        """An empty menu returns None without asking for input."""
        with patch("builtins.input") as fake_input:
            result, _ = run_quietly(ui.show_menu, [])
        self.assertIsNone(result)
        fake_input.assert_not_called()

    def test_choose_planet_skips_current_planet(self):
        """The current planet is not offered, and the right planet is returned."""
        planets = [FakePlanet("Home"), FakePlanet("Ignis"), FakePlanet("Glacia")]
        with patch("builtins.input", side_effect=["2"]):
            result, printed = run_quietly(ui.choose_planet, planets, "Home")
        self.assertIs(result, planets[2])
        self.assertNotIn("Home", printed)

    def test_choose_planet_stay(self):
        """Choosing 0 returns None."""
        planets = [FakePlanet("Home"), FakePlanet("Ignis")]
        with patch("builtins.input", side_effect=["0"]):
            result, _ = run_quietly(ui.choose_planet, planets, "Home")
        self.assertIsNone(result)

    def test_choose_planet_nowhere_to_go(self):
        """With no other planets, None is returned without asking."""
        with patch("builtins.input") as fake_input:
            result, _ = run_quietly(ui.choose_planet, [FakePlanet("Home")], "Home")
        self.assertIsNone(result)
        fake_input.assert_not_called()


class TestScreens(unittest.TestCase):
    """The display-only screens show the right information."""

    def test_show_status(self):
        """Stats, credits and cargo all appear."""
        _, printed = run_quietly(ui.show_status, FakeShip(), "Ignis")
        self.assertIn("Location: Ignis", printed)
        self.assertIn("40/100", printed)
        self.assertIn("Credits: 75", printed)
        self.assertIn("water x5", printed)

    def test_show_message_skips_empty(self):
        """Messages are shown, but None and empty text print nothing."""
        _, printed = run_quietly(ui.show_message, "Hello")
        self.assertEqual(printed, ">> Hello\n")
        for empty in (None, ""):
            _, printed = run_quietly(ui.show_message, empty)
            self.assertEqual(printed, "")

    def test_show_ending(self):
        """The win and loss screens say different things."""
        _, won = run_quietly(ui.show_ending, True, FakeShip())
        _, lost = run_quietly(ui.show_ending, False, FakeShip())
        self.assertIn("MISSION ACCOMPLISHED", won)
        self.assertIn("GAME OVER", lost)


if __name__ == "__main__":
    unittest.main()
