
import unittest
from unittest.mock import patch

from mission import Mission, load_missions
from data import MISSIONS

# Temporary spaceship used for mission testing.
class FakeShip:

    def __init__(self):
        self.cargo = {}
        self.credits = 50

    # Checks whether enough resources exist in cargo.
    def has_cargo(self, resource, amount):
        return self.cargo.get(resource, 0) >= amount

    # Removes resources from cargo.
    def remove_cargo(self, resource, amount):

        if amount <= 0 or not self.has_cargo(resource, amount):
            return False

        self.cargo[resource] -= amount

        if self.cargo[resource] == 0:
            del self.cargo[resource]

        return True

    # Adds credits to the spaceship.
    def earn(self, amount):
        self.credits += amount


# Unit tests for the Mission class.
class TestMission(unittest.TestCase):

    # Creates fresh objects before every test.
        # Creates independent objects before every test.
    def setUp(self):

        self.ship = FakeShip()

        self.delivery = Mission(
            mission_id=1,
            name="Water Delivery",
            description="Test delivery mission.",
            mission_type="delivery",
            reward=100,
            resource="water",
            amount=10,
            destination="Ignis"
        )

        self.exploration = Mission(
            mission_id=2,
            name="Explore the Universe",
            description="Test exploration mission.",
            mission_type="visit",
            reward=200
        )

        self.collection = Mission(
            mission_id=3,
            name="Crystal Collector",
            description="Test collection mission.",
            mission_type="collect",
            reward=150,
            resource="rare_crystals",
            amount=5
        )

        self.survival = Mission(
            mission_id=4,
            name="Space Survivor",
            description="Test survival mission.",
            mission_type="survive",
            reward=120,
            amount=3
        )

        self.missions = [
            self.delivery,
            self.exploration,
            self.collection,
            self.survival
        ]

        self.all_planets = [
            "Sea haven",
            "Ignis",
            "Glacia",
            "Verdana",
            "Crystia"
        ]

        test_planets = [
            {"name": name}
            for name in self.all_planets
        ]

        planet_patch = patch("mission.PLANETS", test_planets)
        planet_patch.start()
        self.addCleanup(planet_patch.stop)
    # Tests whether all four missions load correctly.
    
    
    # Tests whether all missions start as incomplete.
    def test_initial_status(self):

        for mission in self.missions:
            self.assertFalse(mission.done)

    # Tests successful resource delivery.
    def test_successful_delivery(self):

        self.ship.cargo["water"] = 15

        result = self.delivery.complete(
            self.ship, "Ignis", [], 0
        )

        self.assertIsNotNone(result)
        self.assertTrue(self.delivery.done)
        self.assertEqual(self.ship.cargo["water"], 5)
        self.assertEqual(self.ship.credits, 150)

    # Tests delivery at the wrong planet.
    def test_wrong_destination(self):

        self.ship.cargo["water"] = 15

        result = self.delivery.complete(
            self.ship, "Glacia", [], 0
        )

        self.assertIsNone(result)
        self.assertFalse(self.delivery.done)
        self.assertEqual(self.ship.cargo["water"], 15)
        self.assertEqual(self.ship.credits, 50)

    # Tests delivery with insufficient resources.
    def test_insufficient_delivery_resources(self):

        self.ship.cargo["water"] = 5

        result = self.delivery.complete(
            self.ship, "Ignis", [], 0
        )

        self.assertIsNone(result)
        self.assertFalse(self.delivery.done)
        self.assertEqual(self.ship.cargo["water"], 5)
        self.assertEqual(self.ship.credits, 50)

    # Tests delivery with the exact required amount.
    def test_exact_delivery_amount(self):

        self.ship.cargo["water"] = 10

        result = self.delivery.complete(
            self.ship, "Ignis", [], 0
        )

        self.assertIsNotNone(result)
        self.assertTrue(self.delivery.done)
        self.assertNotIn("water", self.ship.cargo)
        self.assertEqual(self.ship.credits, 150)

    # Tests whether duplicate rewards are prevented.
    def test_duplicate_reward(self):

        self.ship.cargo["water"] = 20

        first_result = self.delivery.complete(
            self.ship, "Ignis", [], 0
        )

        second_result = self.delivery.complete(
            self.ship, "Ignis", [], 0
        )

        self.assertIsNotNone(first_result)
        self.assertIsNone(second_result)
        self.assertEqual(self.ship.credits, 150)
        self.assertEqual(self.ship.cargo["water"], 10)

    # Tests exploration when not all planets are visited.
    def test_incomplete_exploration(self):

        visited = ["Sea haven", "Ignis"]

        result = self.exploration.complete(
            self.ship, "Ignis", visited, 0
        )

        self.assertIsNone(result)
        self.assertFalse(self.exploration.done)
        self.assertEqual(self.ship.credits, 50)

    # Tests successful exploration.
    def test_successful_exploration(self):

        result = self.exploration.complete(
            self.ship, "Crystia", self.all_planets, 0
        )

        self.assertIsNotNone(result)
        self.assertTrue(self.exploration.done)
        self.assertEqual(self.ship.credits, 250)

    # Tests whether duplicate visits count incorrectly.
    def test_duplicate_planet_visits(self):

        visited = ["Ignis"] * 5

        result = self.exploration.is_complete(
            self.ship, "Ignis", visited, 0
        )

        self.assertFalse(result)

    # Tests successful resource collection.
    def test_successful_collection(self):

        self.ship.cargo["rare_crystals"] = 5

        result = self.collection.complete(
            self.ship, "Crystia", [], 0
        )

        self.assertIsNotNone(result)
        self.assertTrue(self.collection.done)
        self.assertEqual(self.ship.credits, 200)

        # Collection missions do not consume resources.
        self.assertEqual(
            self.ship.cargo["rare_crystals"], 5
        )

    # Tests collection with insufficient resources.
    def test_insufficient_collection_resources(self):

        self.ship.cargo["rare_crystals"] = 4

        result = self.collection.complete(
            self.ship, "Crystia", [], 0
        )

        self.assertIsNone(result)
        self.assertFalse(self.collection.done)
        self.assertEqual(self.ship.credits, 50)

    # Tests survival with insufficient events.
    def test_incomplete_survival(self):

        result = self.survival.complete(
            self.ship, "Ignis", [], 2
        )

        self.assertIsNone(result)
        self.assertFalse(self.survival.done)
        self.assertEqual(self.ship.credits, 50)

    # Tests successful survival mission.
    def test_successful_survival(self):

        result = self.survival.complete(
            self.ship, "Ignis", [], 3
        )

        self.assertIsNotNone(result)
        self.assertTrue(self.survival.done)
        self.assertEqual(self.ship.credits, 170)

    # Tests survival beyond the required number of events.
    def test_extra_events(self):

        result = self.survival.is_complete(
            self.ship, "Ignis", [], 5
        )

        self.assertTrue(result)

    # Tests whether checking requirements changes game state.
    def test_check_does_not_award_reward(self):

        self.ship.cargo["water"] = 15

        result = self.delivery.is_complete(
            self.ship, "Ignis", [], 0
        )

        self.assertTrue(result)
        self.assertFalse(self.delivery.done)
        self.assertEqual(self.ship.credits, 50)
        self.assertEqual(self.ship.cargo["water"], 15)

    # Tests whether completed missions remain completed.
    def test_mission_remains_complete(self):

        self.ship.cargo["water"] = 10

        self.delivery.complete(
            self.ship, "Ignis", [], 0
        )

        result = self.delivery.is_complete(
            self.ship, "Glacia", [], 0
        )

        self.assertTrue(result)
        self.assertTrue(self.delivery.done)

    # Tests dictionary conversion and planet loading separately.
class TestPlanetLoading(unittest.TestCase):

    # Tests conversion using an independent dictionary.
    def test_from_dict(self):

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
        self.assertEqual(planet.description, "A planet for testing.")
        self.assertEqual(planet.travel_cost, 12)
        self.assertEqual(planet.resources, {"metals": 40})
        self.assertEqual(planet.hazard, "heat")
        self.assertEqual(planet.hazard_level, 0.5)

    # Tests whether planets load from the shared data.
    def test_load_planets(self):

        planets = load_planets()

        self.assertEqual(len(planets), len(PLANETS))

        for planet, planet_data in zip(planets, PLANETS):

            self.assertIsInstance(planet, Planet)
            self.assertEqual(planet.name, planet_data["name"])
            self.assertEqual(planet.description, planet_data["description"])
            self.assertEqual(planet.travel_cost, planet_data["travel_cost"])
            self.assertEqual(planet.resources, planet_data["resources"])
            self.assertEqual(planet.hazard, planet_data["hazard"])
            self.assertEqual(planet.hazard_level, planet_data["hazard_level"])

    # Tests whether planet resources are copied independently.
    def test_original_data_unchanged(self):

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

        with patch("planet.PLANETS", test_data):

            first_planets = load_planets()
            second_planets = load_planets()

            first_planets[0].resources["metals"] = 10

            self.assertEqual(
                test_data[0]["resources"]["metals"], 30
            )

            self.assertEqual(
                second_planets[0].resources["metals"], 30
            )
    

# Runs the tests when the file is executed directly.
if __name__ == "__main__":
    unittest.main()
