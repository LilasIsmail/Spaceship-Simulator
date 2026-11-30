
import random
from data import PLANETS, HAZARDS


# Represents a planet in the game.
class Planet:

    # Initializes the attributes of a planet.
    def __init__(self, name, description, travel_cost,
                 resources, hazard, hazard_level):

        self.name = name
        self.description = description
        self.travel_cost = travel_cost
        self.resources = resources.copy()
        self.hazard = hazard
        self.hazard_level = hazard_level

    # Creates a Planet object from a dictionary.
    @classmethod
    def from_dict(cls, planet_data):

        return cls(
            planet_data["name"],
            planet_data["description"],
            planet_data["travel_cost"],
            planet_data["resources"],
            planet_data["hazard"],
            planet_data["hazard_level"]
        )

    # Returns resources that are still available for mining.
    def available_resources(self):

        available = {}

        for resource, amount in self.resources.items():

            if amount > 0:
                available[resource] = amount

        return available

    # Transfers resources from the planet to the spaceship.
    def mine(self, ship, resource, amount):

        energy_cost = 5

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

    # Randomly determines whether a planetary hazard occurs.
    def hazard_check(self, ship, rng=None):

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


# Creates Planet objects using the shared planet data.
def load_planets():

    planets = []

    for planet_data in PLANETS:
        planet = Planet.from_dict(planet_data)
        planets.append(planet)

    return planets
