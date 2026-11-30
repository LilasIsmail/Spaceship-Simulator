
from data import MISSIONS, PLANETS


# Represents a mission in the game.
class Mission:

    # Initializes the attributes of a mission.
    def __init__(self, mission_id, name, description,
                 mission_type, reward, resource=None,
                 amount=0, destination=None):

        self.id = mission_id
        self.name = name
        self.description = description
        self.mission_type = mission_type
        self.reward = reward
        self.resource = resource
        self.amount = amount
        self.destination = destination
        self.done = False

    # Creates a Mission object from a dictionary.
    @classmethod
    def from_dict(cls, mission_data):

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

    # Checks whether the mission requirements are satisfied.
    def is_complete(self, ship, current_planet,
                    visited_planets, events_survived):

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

    # Completes a mission and rewards the player.
    def complete(self, ship, current_planet,
                 visited_planets, events_survived):

        # Prevent the same mission from being rewarded twice.
        if self.done:
            return None

        # Check whether all requirements are satisfied.
        if not self.is_complete(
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


# Creates Mission objects using the shared mission data.
def load_missions():

    missions = []

    for mission_data in MISSIONS:

        mission = Mission.from_dict(mission_data)
        missions.append(mission)

    return missions
