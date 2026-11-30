
import unittest
import random

from planet import Planet, load_planets
from data import PLANETS


# Temporary spaceship used for independent testing.
class FakeShip:

    def __init__(self):
        self.energy = 100
        self.hull = 100
        self.cargo = {}
        self.cargo_capacity = 20

    # Returns remaining cargo space.
    def cargo_space_left(self):
        return self.cargo_capacity - sum(self.cargo.values())

    # Adds resources to the ship.
    def add_cargo(self, resource, amount):

        if amount <= 0 or amount > self.cargo_space_left():
            return False

        self.cargo[resource] = (
            self.cargo.get(resource, 0) + amount
        )

        return True

    # Reduces the ship's energy.
    def use_energy(self, amount):

        if amount < 0 or amount > self.energy:
            return False

        self.energy -= amount
        return True

    # Reduces the ship's hull health.
    def damage(self, amount):
        self.hull = max(0, self.hull - amount)


# Unit tests for the Planet class.
class TestPlanet(unittest.TestCase):

    # Creates fresh objects before each test.
    def setUp(self):
        self.ship = FakeShip()
        self.planets = load_planets()
        self.ignis = self.planets[1]
        self.glacia = self.planets[2]

    # Tests whether all five planets load.
    def test_load_planets(self):

        self.assertEqual(len(self.planets), 5)

        for planet in self.planets:
            self.assertIsInstance(planet, Planet)

    # Tests whether planet attributes are correct.
    def test_from_dict(self):

        self.assertEqual(self.ignis.name, "Ignis")
        self.assertEqual(self.ignis.travel_cost, 15)
        self.assertEqual(self.ignis.hazard, "heat")

    # Tests whether mining successfully transfers resources.
    def test_successful_mining(self):

        result = self.ignis.mine(
            self.ship, "metals", 10
        )

        self.assertTrue(result)
        self.assertEqual(self.ship.cargo["metals"], 10)
        self.assertEqual(self.ignis.resources["metals"], 20)
        self.assertEqual(self.ship.energy, 95)

    # Tests mining a resource that does not exist.
    def test_invalid_resource(self):

        result = self.ignis.mine(
            self.ship, "water", 5
        )

        self.assertFalse(result)
        self.assertEqual(self.ship.cargo, {})
        self.assertEqual(self.ship.energy, 100)

    # Tests invalid mining quantities.
    def test_invalid_amount(self):

        for amount in [0, -5, 2.5, True]:

            result = self.ignis.mine(
                self.ship, "metals", amount
            )

            self.assertFalse(result)

        self.assertEqual(self.ignis.resources["metals"], 30)
        self.assertEqual(self.ship.cargo, {})
        self.assertEqual(self.ship.energy, 100)

    # Tests mining more resources than are available.
    def test_insufficient_resources(self):

        self.ship.cargo_capacity = 100

        result = self.ignis.mine(
            self.ship, "metals", 35
        )

        self.assertFalse(result)
        self.assertEqual(self.ignis.resources["metals"], 30)
        self.assertEqual(self.ship.cargo, {})
        self.assertEqual(self.ship.energy, 100)

    # Tests mining when cargo space is insufficient.
    def test_insufficient_cargo_space(self):

        self.ship.add_cargo("water", 18)

        result = self.ignis.mine(
            self.ship, "metals", 5
        )

        self.assertFalse(result)
        self.assertEqual(self.ship.cargo, {"water": 18})
        self.assertEqual(self.ignis.resources["metals"], 30)
        self.assertEqual(self.ship.energy, 100)

    # Tests mining when energy is insufficient.
    def test_insufficient_energy(self):

        self.ship.energy = 3

        result = self.ignis.mine(
            self.ship, "metals", 5
        )

        self.assertFalse(result)
        self.assertEqual(self.ship.cargo, {})
        self.assertEqual(self.ignis.resources["metals"], 30)
        self.assertEqual(self.ship.energy, 3)

    # Tests whether depleted resources are excluded.
    def test_available_resources(self):

        self.glacia.resources["ice"] = 0

        self.assertEqual(
            self.glacia.available_resources(),
            {"water": 30}
        )

    # Tests whether the original game data remains unchanged.
    def test_original_data_unchanged(self):

        self.ignis.mine(self.ship, "metals", 10)

        self.assertEqual(
            PLANETS[1]["resources"]["metals"], 30
        )

    # Tests whether a safe planet causes no damage.
    def test_safe_planet(self):

        sea_haven = self.planets[0]

        result = sea_haven.hazard_check(
            self.ship, random.Random(1)
        )

        self.assertIsNone(result)
        self.assertEqual(self.ship.hull, 100)
        self.assertEqual(self.ship.energy, 100)

    # Tests whether heat hazards damage the hull.
    def test_heat_hazard(self):

        result = self.ignis.hazard_check(
            self.ship, random.Random(1)
        )

        self.assertIsNotNone(result)
        self.assertIn("Heat", result)
        self.assertGreaterEqual(self.ship.hull, 85)
        self.assertLessEqual(self.ship.hull, 95)
        self.assertEqual(self.ship.energy, 100)

    # Tests whether storms reduce energy.
    def test_storm_hazard(self):

        result = self.glacia.hazard_check(
            self.ship, random.Random(1)
        )

        self.assertIsNotNone(result)
        self.assertIn("Storm", result)
        self.assertGreaterEqual(self.ship.energy, 85)
        self.assertLessEqual(self.ship.energy, 95)
        self.assertEqual(self.ship.hull, 100)

    # Tests whether a hazard can be avoided.
    def test_no_hazard_occurs(self):

        result = self.ignis.hazard_check(
            self.ship, random.Random(2)
        )

        self.assertIsNone(result)
        self.assertEqual(self.ship.hull, 100)

    # Tests whether energy is prevented from becoming negative.
    def test_energy_cannot_be_negative(self):

        self.ship.energy = 3

        self.glacia.hazard_check(
            self.ship, random.Random(1)
        )

        self.assertEqual(self.ship.energy, 0)


# Runs the tests when the file is executed directly.
if __name__ == "__main__":
    unittest.main()
