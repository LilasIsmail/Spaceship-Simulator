"""Unit tests for the Spaceship class.

Run all tests from the project folder: python -m unittest discover tests
"""

import re
import unittest
from types import SimpleNamespace

from core.ship import Spaceship, SHIP_TYPES


def fake_planet(name, cost):
    """Fake planet with only the attributes Spaceship needs."""
    return SimpleNamespace(name=name, travel_cost=cost)


class TestSpaceship(unittest.TestCase):
    """Travel, stat limits, cargo, credits and rejection of bad values."""

    def setUp(self):
        """A fresh ship and two fake planets before each test."""
        self.ship = Spaceship("Test")
        self.near = fake_planet("Near", 25)
        self.far = fake_planet("Far", 200)

    def test_travel(self):
        """Travel spends fuel, moves the ship and records the visit."""
        self.assertTrue(self.ship.travel(self.near))
        self.assertEqual(self.ship.fuel, 75)
        self.assertIs(self.ship.location, self.near)
        self.assertIn("Near", self.ship.planets_visited)

    def test_travel_refused(self):
        """Travel fails without changes when already there or short of fuel."""
        self.ship.travel(self.near)
        self.assertFalse(self.ship.travel(self.near))
        self.assertFalse(self.ship.travel(self.far))
        self.assertEqual(self.ship.fuel, 75)
        self.assertTrue(self.ship.is_stranded(self.far.travel_cost))

    def test_limits(self):
        """Stats never go below 0 or above their maximum."""
        self.ship.damage(150)
        self.assertEqual(self.ship.hull, 0)
        self.assertTrue(self.ship.is_destroyed())
        self.ship.repair(500)
        self.assertEqual(self.ship.hull, self.ship.max_hull)
        self.ship.refuel(50)
        self.assertEqual(self.ship.fuel, self.ship.max_fuel)
        self.assertEqual(self.ship.lose_energy(500), 100)
        self.assertEqual(self.ship.energy, 0)

    def test_use_energy(self):
        """Use_energy refuses (and changes nothing) when energy is short."""
        self.assertTrue(self.ship.use_energy(60))
        self.assertFalse(self.ship.use_energy(60))
        self.assertEqual(self.ship.energy, 40)

    def test_cargo(self):
        """Cargo respects capacity and keeps the running total correct."""
        self.assertTrue(self.ship.add_cargo("metals", 30))
        self.assertFalse(self.ship.add_cargo("water", 25))   # only 20 spaces left
        self.assertFalse(self.ship.remove_cargo("water", 1))
        self.assertTrue(self.ship.remove_cargo("metals", 30))
        self.assertEqual(self.ship.cargo, {})
        self.assertEqual(self.ship.cargo_used, 0)

    def test_credits(self):
        """Spending fails without enough credits; spending 0 is allowed."""
        self.ship.earn(20)
        self.assertFalse(self.ship.spend(30))
        self.assertTrue(self.ship.spend(0))
        self.assertTrue(self.ship.spend(20))
        self.assertEqual(self.ship.credits, 0)

    def test_negative_amounts_rejected(self):
        """Negative amounts raise ValueError instead of silently corrupting stats."""
        for method in (self.ship.damage, self.ship.repair, self.ship.refuel, self.ship.recharge,
                       self.ship.lose_fuel, self.ship.lose_energy, self.ship.use_energy,
                       self.ship.earn, self.ship.spend, self.ship.can_afford):
            with self.assertRaises(ValueError, msg=method.__name__):
                method(-5)
        self.assertEqual(self.ship.status(), Spaceship("Test").status())   # nothing changed

    def test_non_whole_amounts_rejected(self):
        """Non-whole amounts (decimals, True/False, text) raise TypeError."""
        for bad in (2.5, True, "10"):
            with self.assertRaises(TypeError):
                self.ship.damage(bad)
            with self.assertRaises(TypeError):
                self.ship.add_cargo("water", bad)

    def test_zero_cargo_rejected(self):
        """Cargo quantities must be at least 1."""
        for method in (self.ship.add_cargo, self.ship.remove_cargo, self.ship.has_cargo):
            with self.assertRaises(ValueError):
                method("water", 0)

    def test_unknown_ship_type_rejected(self):
        """A ship type that is not in SHIP_TYPES raises an error."""
        with self.assertRaises(ValueError):
            Spaceship("Bad", ship_type="submarine")

    def test_status_copy(self):
        """Status() returns a copy of the cargo, so callers cannot change the hold."""
        self.ship.add_cargo("water", 5)
        self.ship.status()["cargo"]["water"] = 999
        self.assertEqual(self.ship.cargo["water"], 5)



class TestShipTypes(unittest.TestCase):
    """The five ship types and the ships built from them."""

    def test_five_types_with_every_field(self):
        """There are five types, each with a name, model, colour, description and four positive stats."""
        self.assertEqual(len(SHIP_TYPES), 5)
        for key, info in SHIP_TYPES.items():
            with self.subTest(ship=key):
                self.assertEqual(set(info), {"name", "model", "color", "description", "stats"})
                self.assertRegex(info["color"], re.compile(r"^#[0-9a-f]{6}$", re.IGNORECASE))
                self.assertTrue(info["description"].strip())
                self.assertEqual(set(info["stats"]),
                                 {"max_fuel", "max_energy", "max_hull", "cargo_capacity"})
                for value in info["stats"].values():
                    self.assertIs(type(value), int)
                    self.assertGreater(value, 0)

    def test_types_are_all_different(self):
        """No two types share a name, model, colour, description or set of stats."""
        for field in ("name", "model", "color", "description"):
            values = [info[field] for info in SHIP_TYPES.values()]
            self.assertEqual(len(values), len(set(values)), field)
        stats = [tuple(sorted(info["stats"].items())) for info in SHIP_TYPES.values()]
        self.assertEqual(len(stats), len(set(stats)))

    def test_ship_uses_its_type(self):
        """A new ship starts full, with its type's maximums, and reports its type in status()."""
        for key, info in SHIP_TYPES.items():
            with self.subTest(ship=key):
                ship = Spaceship("Test", key)
                status = ship.status()
                for stat, maximum in info["stats"].items():
                    self.assertEqual(getattr(ship, stat), maximum)
                self.assertEqual((ship.fuel, ship.energy, ship.hull),
                                 (ship.max_fuel, ship.max_energy, ship.max_hull))
                self.assertEqual((status["ship_type"], status["model"], status["color"]),
                                 (info["name"], info["model"], info["color"]))

    def test_default_type_is_explorer(self):
        """Without a type, a ship is an Explorer."""
        self.assertEqual(Spaceship("Test").ship_type, "explorer")


if __name__ == "__main__":
    unittest.main()