"""Unit tests for RandomEvent and EventSystem.

Run all tests from the project folder: python -m unittest discover tests
"""

import random
import unittest

from config.data import RESOURCES
from core.events import EventSystem, RandomEvent, DEFAULT_EVENTS, SALVAGE, EVENT_CHANCE
from core.ship import Spaceship


class TestEvents(unittest.TestCase):
    """Event effects, repeatability, event rate and data consistency."""

    def test_salvage_matches_data(self):
        """Every salvage item is a real resource from data.py."""
        self.assertTrue(set(SALVAGE) <= set(RESOURCES))

    def test_every_event_applies(self):
        """Each default event changes the ship and returns a message."""
        for event in DEFAULT_EVENTS:
            ship = Spaceship("T")
            ship.earn(100)
            before = ship.status()
            message = event.apply(ship, random.Random(0))
            self.assertIsInstance(message, str, event.name)
            self.assertNotEqual(ship.status(), before, event.name)

    def test_chance_limits(self):
        """A chance of 0 never triggers; a chance of 1 always does."""
        ship = Spaceship("T")
        self.assertIsNone(EventSystem(random.Random(1), chance=0).roll(ship))
        self.assertIsNotNone(EventSystem(random.Random(1), chance=1).roll(ship))

    def test_seed_repeats(self):
        """The same seed gives the same events (needed for the demo script)."""
        system_a, system_b = EventSystem(random.Random(7)), EventSystem(random.Random(7))
        ship_a, ship_b = Spaceship("A"), Spaceship("B")
        run_a = [system_a.roll(ship_a) for _ in range(20)]
        run_b = [system_b.roll(ship_b) for _ in range(20)]
        self.assertEqual(run_a, run_b)

    def test_event_rate(self):
        """Over many trips, the event rate stays close to EVENT_CHANCE."""
        system = EventSystem(random.Random(1))
        trips = 10_000
        events = sum(system.roll(Spaceship("T")) is not None for _ in range(trips))
        self.assertAlmostEqual(events / trips, EVENT_CHANCE, delta=0.02)

    def test_custom_table(self):
        """A custom one-event table always picks that event."""
        only = RandomEvent("Test", 1, 5, 5, lambda ship, amount, rng: f"hit {amount}")
        system = EventSystem(random.Random(2), chance=1, events=[only])
        self.assertEqual(system.roll(Spaceship("T")), "hit 5")

    def test_stats_stay_valid(self):
        """Events never push stats out of range, even after many trips."""
        system = EventSystem(random.Random(3), chance=1)
        ship = Spaceship("T")
        for _ in range(500):
            system.roll(ship)
        for stat in (ship.hull, ship.fuel, ship.energy, ship.credits):
            self.assertGreaterEqual(stat, 0)
        self.assertLessEqual(ship.cargo_used, ship.cargo_capacity)


if __name__ == "__main__":
    unittest.main()