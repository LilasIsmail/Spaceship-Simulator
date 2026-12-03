
"""Manage planets, resource mining, and planetary hazards."""

import random
from config.data import PLANETS, HAZARDS, MINING_ENERGY_COST


class Planet:
    """Represent a planet in the game."""

    def __init__(self, name, description, travel_cost,
                 resources, hazard, hazard_level):
        """Initialize a planet with its attributes and resources."""

        self.name = name
        self.description = description
        self.travel_cost = travel_cost
        self.resources = resources.copy()
        self.hazard = hazard
        self.hazard_level = hazard_level

    @classmethod
    def from_dict(cls, planet_data):
        """Create a planet from a configuration dictionary."""

        return cls(
            planet_data["name"],
            planet_data["description"],
            planet_data["travel_cost"],
            planet_data["resources"],
            planet_data["hazard"],
            planet_data["hazard_level"]
        )

    def available_resources(self):
        """Return resources that are still available for mining."""

        available = {}

        for resource, amount in self.resources.items():

            if amount > 0:
                available[resource] = amount

        return available

    def mine(self, ship, resource, amount):
        """Transfer resources to the ship and return True on success."""

        energy_cost = MINING_ENERGY_COST

        # Check whether the requested amount is valid.
        if type(amount) is not int or amount <= 0:
            return False

        # Check whether the resource exists on the planet.
        if resource not in self.resources:
            return False

        # Check whether enough resources are available.
        if self.resources[resource] < amount:
            return False

        # Check whether the ship has enough cargo space.
        if ship.cargo_space_left() < amount:
            return False

        # Check whether the ship has enough energy.
        if ship.energy < energy_cost:
            return False

        # Add the resource to the ship's cargo.
        if not ship.add_cargo(resource, amount):
            return False

        # Consume energy and reduce planetary resources.
        ship.use_energy(energy_cost)
        self.resources[resource] -= amount

        return True

    def hazard_check(self, ship, rng=None):
        """Check for a planetary hazard and apply its effects."""

        if rng is None:
            rng = random

        # Safe planets have no hazards.
        if self.hazard is None:
            return None

        # Determine whether the hazard occurs.
        if rng.random() >= self.hazard_level:
            return None

        # Retrieve the hazard information from data.py.
        hazard_data = HAZARDS[self.hazard]

        damage = rng.randint(
            hazard_data["min_damage"],
            hazard_data["max_damage"]
        )

        # Apply hull damage.
        if hazard_data["stat"] == "hull":

            ship.damage(damage)

            return (
                f"{self.hazard.capitalize()} hazard on "
                f"{self.name}! Hull damage: {damage}."
            )

        # Apply energy loss.
        elif hazard_data["stat"] == "energy":

            energy_loss = min(ship.energy, damage)
            ship.use_energy(energy_loss)

            return (
                f"{self.hazard.capitalize()} hazard on "
                f"{self.name}! Energy lost: {energy_loss}."
            )

        return None


def load_planets():
    """Create planet objects from the shared game data."""

    planets = []

    for planet_data in PLANETS:
        planet = Planet.from_dict(planet_data)
        planets.append(planet)

    return planets
