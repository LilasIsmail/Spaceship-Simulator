
"""Test mission requirements, completion, rewards, and loading."""

import unittest
from unittest.mock import patch

from core.mission import Mission, load_missions
from config.data import MISSIONS


class FakeShip:
    """Simulate spaceship behaviour for mission testing."""

    def __init__(self):
        """Initialize the temporary spaceship."""
        self.cargo = {}
        self.credits = 50

    def has_cargo(self, resource, amount):
        """Check whether sufficient resources exist in cargo."""
        return self.cargo.get(resource, 0) >= amount

    def remove_cargo(self, resource, amount):
        """Remove resources from the ship's cargo."""

        if amount <= 0 or not self.has_cargo(resource, amount):
            return False

        self.cargo[resource] -= amount

        if self.cargo[resource] == 0:
            del self.cargo[resource]

        return True

    def earn(self, amount):
        """Add credits to the spaceship."""
        self.credits += amount


class TestMission(unittest.TestCase):
    """Test mission behaviour using independent objects."""

    def setUp(self):
        """Create independent objects before each test."""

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

        planet_patch = patch("core.mission.PLANETS", test_planets)
        planet_patch.start()
        self.addCleanup(planet_patch.stop)

    def test_initial_status(self):
        """Verify that all missions start as incomplete."""

        for mission in self.missions:
            self.assertFalse(mission.done)

    def test_successful_delivery(self):
        """Verify successful resource delivery and rewards."""

        self.ship.cargo["water"] = 15

        result = self.delivery.complete(
            self.ship, "Ignis", [], 0
        )

        self.assertIsNotNone(result)
        self.assertTrue(self.delivery.done)
        self.assertEqual(self.ship.cargo["water"], 5)
        self.assertEqual(self.ship.credits, 150)

    def test_wrong_destination(self):
        """Reject delivery at an incorrect destination."""

        self.ship.cargo["water"] = 15

        result = self.delivery.complete(
            self.ship, "Glacia", [], 0
        )

        self.assertIsNone(result)
        self.assertFalse(self.delivery.done)
        self.assertEqual(self.ship.cargo["water"], 15)
        self.assertEqual(self.ship.credits, 50)

    def test_insufficient_delivery_resources(self):
        """Reject delivery when resources are insufficient."""

        self.ship.cargo["water"] = 5

        result = self.delivery.complete(
            self.ship, "Ignis", [], 0
        )

        self.assertIsNone(result)
        self.assertFalse(self.delivery.done)
        self.assertEqual(self.ship.cargo["water"], 5)
        self.assertEqual(self.ship.credits, 50)

    def test_exact_delivery_amount(self):
        """Verify delivery with the exact required quantity."""

        self.ship.cargo["water"] = 10

        result = self.delivery.complete(
            self.ship, "Ignis", [], 0
        )

        self.assertIsNotNone(result)
        self.assertTrue(self.delivery.done)
        self.assertNotIn("water", self.ship.cargo)
        self.assertEqual(self.ship.credits, 150)

    def test_duplicate_reward(self):
        """Verify that a mission cannot be rewarded twice."""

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

    def test_incomplete_exploration(self):
        """Reject exploration when planets remain unvisited."""

        visited = ["Sea haven", "Ignis"]

        result = self.exploration.complete(
            self.ship, "Ignis", visited, 0
        )

        self.assertIsNone(result)
        self.assertFalse(self.exploration.done)
        self.assertEqual(self.ship.credits, 50)

    def test_successful_exploration(self):
        """Verify completion after visiting every planet."""

        result = self.exploration.complete(
            self.ship, "Crystia", self.all_planets, 0
        )

        self.assertIsNotNone(result)
        self.assertTrue(self.exploration.done)
        self.assertEqual(self.ship.credits, 250)

    def test_duplicate_planet_visits(self):
        """Verify that repeated visits cannot replace unique visits."""

        visited = ["Ignis"] * 5

        result = self.exploration.requirements_met(
            self.ship, "Ignis", visited, 0
        )

        self.assertFalse(result)

    def test_successful_collection(self):
        """Verify successful collection without consuming cargo."""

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

    def test_insufficient_collection_resources(self):
        """Reject collection when resources are insufficient."""

        self.ship.cargo["rare_crystals"] = 4

        result = self.collection.complete(
            self.ship, "Crystia", [], 0
        )

        self.assertIsNone(result)
        self.assertFalse(self.collection.done)
        self.assertEqual(self.ship.credits, 50)

    def test_incomplete_survival(self):
        """Reject survival missions with insufficient events."""

        result = self.survival.complete(
            self.ship, "Ignis", [], 2
        )

        self.assertIsNone(result)
        self.assertFalse(self.survival.done)
        self.assertEqual(self.ship.credits, 50)

    def test_successful_survival(self):
        """Verify completion after surviving enough events."""

        result = self.survival.complete(
            self.ship, "Ignis", [], 3
        )

        self.assertIsNotNone(result)
        self.assertTrue(self.survival.done)
        self.assertEqual(self.ship.credits, 170)

    def test_extra_events(self):
        """Accept event counts above the required amount."""

        result = self.survival.requirements_met(
            self.ship, "Ignis", [], 5
        )

        self.assertTrue(result)

    def test_check_does_not_award_reward(self):
        """Verify that checking requirements does not change state."""

        self.ship.cargo["water"] = 15

        result = self.delivery.requirements_met(
            self.ship, "Ignis", [], 0
        )

        self.assertTrue(result)
        self.assertFalse(self.delivery.done)
        self.assertEqual(self.ship.credits, 50)
        self.assertEqual(self.ship.cargo["water"], 15)

    def test_mission_remains_complete(self):
        """Verify that completed missions remain completed."""

        self.ship.cargo["water"] = 10

        self.delivery.complete(
            self.ship, "Ignis", [], 0
        )

        result = self.delivery.requirements_met(
            self.ship, "Glacia", [], 0
        )

        self.assertTrue(result)
        self.assertTrue(self.delivery.done)


class TestMissionLoading(unittest.TestCase):
    """Test mission conversion and loading separately."""

    def test_from_dict(self):
        """Verify conversion using an independent dictionary."""

        mission_data = {
            "id": 10,
            "name": "Test Delivery",
            "description": "Deliver test resources.",
            "type": "delivery",
            "resource": "water",
            "amount": 7,
            "destination": "Test Planet",
            "reward": 80
        }

        mission = Mission.from_dict(mission_data)

        self.assertEqual(mission.id, 10)
        self.assertEqual(mission.name, "Test Delivery")
        self.assertEqual(mission.resource, "water")
        self.assertEqual(mission.amount, 7)
        self.assertEqual(mission.destination, "Test Planet")
        self.assertEqual(mission.reward, 80)
        self.assertEqual(mission.mission_type, "delivery")
        self.assertEqual(
            mission.description, "Deliver test resources."
        )
        self.assertFalse(mission.done)

    def test_load_missions(self):
        """Verify that loaded missions match the shared data."""

        missions = load_missions()

        self.assertEqual(len(missions), len(MISSIONS))

        for mission, mission_data in zip(missions, MISSIONS):

            self.assertIsInstance(mission, Mission)
            self.assertEqual(mission.id, mission_data["id"])
            self.assertEqual(mission.name, mission_data["name"])
            self.assertEqual(mission.reward, mission_data["reward"])
            self.assertEqual(mission.mission_type, mission_data["type"])
            self.assertEqual(
                mission.description, mission_data["description"]
            )
            self.assertEqual(
                mission.resource, mission_data.get("resource")
            )
            self.assertEqual(
                mission.amount, mission_data.get("amount", 0)
            )
            self.assertEqual(
                mission.destination, mission_data.get("destination")
            )
            self.assertFalse(mission.done)

    def test_fresh_missions(self):
        """Verify that each load creates independent mission objects."""

        test_data = [
            {
                "id": 1,
                "name": "Test Mission",
                "description": "Survive an event.",
                "type": "survive",
                "amount": 1,
                "reward": 50
            }
        ]

        with patch("core.mission.MISSIONS", test_data):

            first_missions = load_missions()
            second_missions = load_missions()

            first_missions[0].done = True

            self.assertIsNot(
                first_missions[0], second_missions[0]
            )

            self.assertFalse(second_missions[0].done)


# Run the tests when the file is executed directly.
if __name__ == "__main__":
    unittest.main()
