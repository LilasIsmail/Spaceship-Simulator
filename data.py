
"""Define and validate shared game configuration data."""


# Gameplay settings.
MINING_ENERGY_COST = 5


# All resources that can be collected.
RESOURCES = [
    "metals",
    "water",
    "ice",
    "food",
    "supplies",
    "rare_crystals"
]


# Types of planetary hazards and their effects.
HAZARDS = {
    "heat": {
        "stat": "hull",
        "min_damage": 5,
        "max_damage": 15
    },
    "storm": {
        "stat": "energy",
        "min_damage": 5,
        "max_damage": 15
    },
    "wildlife": {
        "stat": "hull",
        "min_damage": 5,
        "max_damage": 10
    }
}


# Planets and their individual characteristics.
PLANETS = [
    {
        "name": "Sea haven",
        "description": "A safe home station with fuel refills.",
        "travel_cost": 5,
        "resources": {},
        "hazard": None,
        "hazard_level": 0.0
    },
    {
        "name": "Ignis",
        "description": "A volcanic planet rich in metals.",
        "travel_cost": 15,
        "resources": {
            "metals": 30
        },
        "hazard": "heat",
        "hazard_level": 0.4
    },
    {
        "name": "Glacia",
        "description": "An icy moon with powerful storms.",
        "travel_cost": 15,
        "resources": {
            "water": 30,
            "ice": 20
        },
        "hazard": "storm",
        "hazard_level": 0.3
    },
    {
        "name": "Verdana",
        "description": "A jungle planet with hostile wildlife.",
        "travel_cost": 20,
        "resources": {
            "food": 25,
            "supplies": 20
        },
        "hazard": "wildlife",
        "hazard_level": 0.3
    },
    {
        "name": "Crystia",
        "description": "A distant asteroid rich in rare crystals.",
        "travel_cost": 30,
        "resources": {
            "rare_crystals": 15
        },
        "hazard": None,
        "hazard_level": 0.0
    }
]


# Mission objectives and rewards.
MISSIONS = [
    {
        "id": 1,
        "name": "Water Delivery",
        "description": "Deliver 10 units of water to Ignis.",
        "type": "delivery",
        "resource": "water",
        "amount": 10,
        "destination": "Ignis",
        "reward": 100
    },
    {
        "id": 2,
        "name": "Explore the Universe",
        "description": "Visit every planet.",
        "type": "visit",
        "reward": 200
    },
    {
        "id": 3,
        "name": "Crystal Collector",
        "description": "Collect 5 rare crystals.",
        "type": "collect",
        "resource": "rare_crystals",
        "amount": 5,
        "reward": 150
    },
    {
        "id": 4,
        "name": "Space Survivor",
        "description": "Survive 3 random events.",
        "type": "survive",
        "amount": 3,
        "reward": 120
    }
]


def validate_data():
    """Return True if the shared game configuration passes validation."""

    planet_names = []

    # Validate planetary data.
    for planet in PLANETS:

        if planet["name"] in planet_names:
            return False

        planet_names.append(planet["name"])

        if planet["travel_cost"] < 0:
            return False

        if not 0 <= planet["hazard_level"] <= 1:
            return False

        if planet["hazard"] is not None:
            if planet["hazard"] not in HAZARDS:
                return False

        for resource, amount in planet["resources"].items():

            if resource not in RESOURCES:
                return False

            if type(amount) is not int or amount < 0:
                return False

    # Validate mission data.
    mission_ids = []

    for mission in MISSIONS:

        if mission["id"] in mission_ids:
            return False

        mission_ids.append(mission["id"])

        if mission["reward"] <= 0:
            return False

        if mission["type"] not in [
            "delivery", "collect", "visit", "survive"
        ]:
            return False

        if mission["type"] in [
            "delivery", "collect", "survive"
        ]:
            if mission.get("amount", 0) <= 0:
                return False

        if mission["type"] in ["delivery", "collect"]:

            if mission.get("resource") not in RESOURCES:
                return False

        if mission["type"] == "delivery":

            if mission.get("destination") not in planet_names:
                return False

    return True
