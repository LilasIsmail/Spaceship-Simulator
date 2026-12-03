
"""Test the validity of the shared game configuration data."""

import unittest
from config import data


class TestPlanetData(unittest.TestCase):
    """Test the validity of the configured planet data."""

    def test_planet_names_are_unique(self):
        """Verify that no two planets have the same name."""

        planet_names = [planet["name"] for planet in data.PLANETS]

        self.assertEqual(len(planet_names), len(set(planet_names)))

    def test_travel_costs_are_non_negative(self):
        """Verify that planet travel costs are not negative."""

        for planet in data.PLANETS:
            with self.subTest(planet=planet["name"]):
                self.assertGreaterEqual(planet["travel_cost"], 0)

    def test_hazard_levels_are_valid(self):
        """Verify that hazard levels are between zero and one."""

        for planet in data.PLANETS:
            with self.subTest(planet=planet["name"]):
                self.assertGreaterEqual(planet["hazard_level"], 0)
                self.assertLessEqual(planet["hazard_level"], 1)

    def test_planet_hazards_are_valid(self):
        """Verify that every planet uses a configured hazard type."""

        for planet in data.PLANETS:
            with self.subTest(planet=planet["name"]):
                if planet["hazard"] is not None:
                    self.assertIn(planet["hazard"], data.HAZARDS)

    def test_planet_resources_are_valid(self):
        """Verify that planets only contain configured resources."""

        for planet in data.PLANETS:
            for resource, amount in planet["resources"].items():
                with self.subTest(
                    planet=planet["name"],
                    resource=resource
                ):
                    self.assertIn(resource, data.RESOURCES)

    def test_planet_resource_amounts_are_valid(self):
        """Verify that resource amounts are non-negative integers."""

        for planet in data.PLANETS:
            for resource, amount in planet["resources"].items():
                with self.subTest(
                    planet=planet["name"],
                    resource=resource
                ):
                    self.assertIs(type(amount), int)
                    self.assertGreaterEqual(amount, 0)


class TestMissionData(unittest.TestCase):
    """Test the validity of the configured mission data."""

    def test_mission_ids_are_unique(self):
        """Verify that no two missions share the same ID."""

        mission_ids = [mission["id"] for mission in data.MISSIONS]

        self.assertEqual(len(mission_ids), len(set(mission_ids)))

    def test_mission_rewards_are_positive(self):
        """Verify that every mission has a positive reward."""

        for mission in data.MISSIONS:
            with self.subTest(mission=mission["name"]):
                self.assertGreater(mission["reward"], 0)

    def test_mission_types_are_valid(self):
        """Verify that every mission uses a supported type."""

        valid_types = ["delivery", "collect", "visit", "survive"]

        for mission in data.MISSIONS:
            with self.subTest(mission=mission["name"]):
                self.assertIn(mission["type"], valid_types)

    def test_required_mission_amounts_are_positive(self):
        """Verify that missions requiring an amount have a positive amount."""

        amount_types = ["delivery", "collect", "survive"]

        for mission in data.MISSIONS:
            if mission["type"] in amount_types:
                with self.subTest(mission=mission["name"]):
                    self.assertIn("amount", mission)
                    self.assertGreater(mission["amount"], 0)

    def test_mission_resources_are_valid(self):
        """Verify that delivery and collection missions use valid resources."""

        resource_types = ["delivery", "collect"]

        for mission in data.MISSIONS:
            if mission["type"] in resource_types:
                with self.subTest(mission=mission["name"]):
                    self.assertIn(mission.get("resource"), data.RESOURCES)

    def test_delivery_destinations_are_valid(self):
        """Verify that delivery missions target existing planets."""

        planet_names = [planet["name"] for planet in data.PLANETS]

        for mission in data.MISSIONS:
            if mission["type"] == "delivery":
                with self.subTest(mission=mission["name"]):
                    self.assertIn(
                        mission.get("destination"),
                        planet_names
                    )


class TestGameSettings(unittest.TestCase):
    """Test the validity of shared gameplay settings."""

    def test_mining_energy_cost_is_positive(self):
        """Verify that mining requires a positive amount of energy."""

        self.assertGreater(data.MINING_ENERGY_COST, 0)


if __name__ == "__main__":
    unittest.main()
