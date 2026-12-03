
"""Test planet behaviour, resource mining, hazards, and loading."""

import unittest
import random
from unittest.mock import patch

from core.planet import Planet, load_planets
from config.data import PLANETS


class FakeShip:
    """Simulate spaceship behaviour for planet testing."""

    def __init__(self):
        """Initialize the temporary spaceship."""
        self.energy = 100
        self.hull = 100
        self.cargo = {}
        self.cargo_capacity = 20

    def cargo_space_left(self):
        """Return the remaining cargo space."""
        return self.cargo_capacity - sum(self.cargo.values())

    def add_cargo(self, resource, amount):
        """Add resources to the ship's cargo."""

        if amount <= 0 or amount > self.cargo_space_left():
            return False

        self.cargo[resource] = self.cargo.get(resource, 0) + amount
        return True

    def use_energy(self, amount):
        """Reduce the ship's energy."""

        if amount < 0 or amount > self.energy:
            return False

        self.energy -= amount
        return True

    def damage(self, amount):
        """Reduce the ship's hull health."""
        self.hull = max(0, self.hull - amount)


class TestPlanet(unittest.TestCase):
    """Test planet behaviour using independent objects."""

    def setUp(self):
        """Create independent objects before each test."""

        self.ship = FakeShip()

        self.sea_haven = Planet(
            name="Sea haven",
            description="Test safe planet.",
            travel_cost=5,
            resources={},
            hazard=None,
            hazard_level=0.0
        )

        self.ignis = Planet(
            name="Ignis",
            description="Test volcanic planet.",
            travel_cost=15,
            resources={"metals": 30},
            hazard="heat",
            hazard_level=0.4
        )

        self.glacia = Planet(
            name="Glacia",
            description="Test icy planet.",
            travel_cost=15,
            resources={"water": 30, "ice": 20},
            hazard="storm",
            hazard_level=0.3
        )

        test_hazards = {
            "heat": {
                "stat": "hull",
                "min_damage": 5,
                "max_damage": 15
            },
            "storm": {
                "stat": "energy",
                "min_damage": 5,
                "max_damage": 15
            }
        }

        hazard_patch = patch("core.planet.HAZARDS", test_hazards)
        hazard_patch.start()
        self.addCleanup(hazard_patch.stop)

        energy_patch = patch("core.planet.MINING_ENERGY_COST", 5)
        energy_patch.start()
        self.addCleanup(energy_patch.stop)

    def test_successful_mining(self):
        """Verify successful mining and resource transfer."""

        result = self.ignis.mine(self.ship, "metals", 10)

        self.assertTrue(result)
        self.assertEqual(self.ship.cargo["metals"], 10)
        self.assertEqual(self.ignis.resources["metals"], 20)
        self.assertEqual(self.ship.energy, 95)

    def test_invalid_resource(self):
        """Reject mining of unavailable resource types."""

        result = self.ignis.mine(self.ship, "water", 5)

        self.assertFalse(result)
        self.assertEqual(self.ship.cargo, {})
        self.assertEqual(self.ship.energy, 100)

    def test_invalid_amount(self):
        """Reject invalid mining quantities."""

        for amount in [0, -5, 2.5, True]:
            with self.subTest(amount=amount):

                result = self.ignis.mine(
                    self.ship, "metals", amount
                )

                self.assertFalse(result)
                self.assertEqual(
                    self.ignis.resources["metals"], 30
                )
                self.assertEqual(self.ship.cargo, {})
                self.assertEqual(self.ship.energy, 100)

    def test_insufficient_resources(self):
        """Reject mining when planetary resources are insufficient."""

        self.ship.cargo_capacity = 100

        result = self.ignis.mine(self.ship, "metals", 35)

        self.assertFalse(result)
        self.assertEqual(self.ignis.resources["metals"], 30)
        self.assertEqual(self.ship.cargo, {})
        self.assertEqual(self.ship.energy, 100)

    def test_insufficient_cargo_space(self):
        """Reject mining when cargo space is insufficient."""

        self.ship.add_cargo("water", 18)

        result = self.ignis.mine(self.ship, "metals", 5)

        self.assertFalse(result)
        self.assertEqual(self.ship.cargo, {"water": 18})
        self.assertEqual(self.ignis.resources["metals"], 30)
        self.assertEqual(self.ship.energy, 100)

    def test_insufficient_energy(self):
        """Reject mining when the ship has insufficient energy."""

        self.ship.energy = 3

        result = self.ignis.mine(self.ship, "metals", 5)

        self.assertFalse(result)
        self.assertEqual(self.ship.cargo, {})
        self.assertEqual(self.ignis.resources["metals"], 30)
        self.assertEqual(self.ship.energy, 3)

    def test_available_resources(self):
        """Verify that depleted resources are excluded."""

        self.glacia.resources["ice"] = 0

        result = self.glacia.available_resources()

        self.assertEqual(result, {"water": 30})

    def test_safe_planet(self):
        """Verify that safe planets do not trigger hazards."""

        result = self.sea_haven.hazard_check(
            self.ship, random.Random(1)
        )

        self.assertIsNone(result)
        self.assertEqual(self.ship.hull, 100)
        self.assertEqual(self.ship.energy, 100)

    def test_heat_hazard(self):
        """Verify that heat hazards damage the ship's hull."""

        result = self.ignis.hazard_check(
            self.ship, random.Random(1)
        )

        self.assertIsNotNone(result)
        self.assertIn("Heat", result)
        self.assertGreaterEqual(self.ship.hull, 85)
        self.assertLessEqual(self.ship.hull, 95)
        self.assertEqual(self.ship.energy, 100)

    def test_storm_hazard(self):
        """Verify that storm hazards reduce the ship's energy."""

        result = self.glacia.hazard_check(
            self.ship, random.Random(1)
        )

        self.assertIsNotNone(result)
        self.assertIn("Storm", result)
        self.assertGreaterEqual(self.ship.energy, 85)
        self.assertLessEqual(self.ship.energy, 95)
        self.assertEqual(self.ship.hull, 100)

    def test_no_hazard_occurs(self):
        """Verify that hazards do not occur on every check."""

        result = self.ignis.hazard_check(
            self.ship, random.Random(2)
        )

        self.assertIsNone(result)
        self.assertEqual(self.ship.hull, 100)
        self.assertEqual(self.ship.energy, 100)

    def test_energy_cannot_be_negative(self):
        """Verify that hazard damage cannot make energy negative."""

        self.ship.energy = 3

        self.glacia.hazard_check(
            self.ship, random.Random(1)
        )

        self.assertEqual(self.ship.energy, 0)


class TestPlanetLoading(unittest.TestCase):
    """Test planet conversion and loading separately."""

    def test_from_dict(self):
        """Verify conversion using an independent dictionary."""

        planet_data = {
            "name": "Test Planet",
            "description": "A planet for testing.",
            "travel_cost": 12,
            "resources": {"metals": 40},
            "hazard": "heat",
            "hazard_level": 0.5
        }

        planet = Planet.from_dict(planet_data)

        self.assertEqual(planet.name, "Test Planet")
        self.assertEqual(
            planet.description, "A planet for testing."
        )
        self.assertEqual(planet.travel_cost, 12)
        self.assertEqual(planet.resources, {"metals": 40})
        self.assertEqual(planet.hazard, "heat")
        self.assertEqual(planet.hazard_level, 0.5)

    def test_load_planets(self):
        """Verify that loaded planets match the shared data."""

        planets = load_planets()

        self.assertEqual(len(planets), len(PLANETS))

        for planet, planet_data in zip(planets, PLANETS):

            self.assertIsInstance(planet, Planet)
            self.assertEqual(
                planet.name, planet_data["name"]
            )
            self.assertEqual(
                planet.description, planet_data["description"]
            )
            self.assertEqual(
                planet.travel_cost, planet_data["travel_cost"]
            )
            self.assertEqual(
                planet.resources, planet_data["resources"]
            )
            self.assertEqual(
                planet.hazard, planet_data["hazard"]
            )
            self.assertEqual(
                planet.hazard_level, planet_data["hazard_level"]
            )

    def test_original_data_unchanged(self):
        """Verify that planet resources are copied independently."""

        test_data = [
            {
                "name": "Test Planet",
                "description": "A planet for testing.",
                "travel_cost": 10,
                "resources": {"metals": 30},
                "hazard": None,
                "hazard_level": 0.0
            }
        ]

        with patch("core.planet.PLANETS", test_data):

            first_planets = load_planets()
            second_planets = load_planets()

            first_planets[0].resources["metals"] = 10

            self.assertEqual(
                test_data[0]["resources"]["metals"], 30
            )

            self.assertEqual(
                second_planets[0].resources["metals"], 30
            )


if __name__ == "__main__":
    unittest.main()
