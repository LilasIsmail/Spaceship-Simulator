
"""Manage mission requirements, completion, and rewards."""

from config.data import MISSIONS, PLANETS


class Mission:
    """Represent a mission in the game."""

    def __init__(self, mission_id, name, description,
                 mission_type, reward, resource=None,
                 amount=0, destination=None):
        """Initialize a mission with its requirements and reward."""

        self.id = mission_id
        self.name = name
        self.description = description
        self.mission_type = mission_type
        self.reward = reward
        self.resource = resource
        self.amount = amount
        self.destination = destination
        self.done = False

    @classmethod
    def from_dict(cls, mission_data):
        """Create a mission from a configuration dictionary."""

        return cls(
            mission_data["id"],
            mission_data["name"],
            mission_data["description"],
            mission_data["type"],
            mission_data["reward"],
            mission_data.get("resource"),
            mission_data.get("amount", 0),
            mission_data.get("destination")
        )

    def requirements_met(self, ship, current_planet,
                    visited_planets, events_survived):
        """Check whether the mission requirements are satisfied."""

        # Completed missions remain completed.
        if self.done:
            return True

        # Delivery mission.
        if self.mission_type == "delivery":

            return (
                current_planet == self.destination
                and ship.has_cargo(self.resource, self.amount)
            )

        # Resource collection mission.
        elif self.mission_type == "collect":

            return ship.has_cargo(
                self.resource, self.amount
            )

        # Planet exploration mission.
        elif self.mission_type == "visit":

            for planet in PLANETS:

                if planet["name"] not in visited_planets:
                    return False

            return True

        # Random event survival mission.
        elif self.mission_type == "survive":

            return events_survived >= self.amount

        return False

    def complete(self, ship, current_planet,
                 visited_planets, events_survived):
        """Complete an eligible mission and award its reward."""

        # Prevent the same mission from being rewarded twice.
        if self.done:
            return None

        # Check whether all requirements are satisfied.
        if not self.requirements_met(
            ship, current_planet,
            visited_planets, events_survived
        ):
            return None

        # Remove delivered resources from the ship's cargo.
        if self.mission_type == "delivery":

            if not ship.remove_cargo(
                self.resource, self.amount
            ):
                return None

        # Award credits and mark the mission as completed.
        ship.earn(self.reward)
        self.done = True

        return (
            f"Mission completed: {self.name}! "
            f"Reward: {self.reward} credits."
        )


def load_missions():
    """Create mission objects from the shared game data."""

    missions = []

    for mission_data in MISSIONS:

        mission = Mission.from_dict(mission_data)
        missions.append(mission)

    return missions
