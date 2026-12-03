"""The Spaceship class: the player's ship and its stats.

Only these methods change ship stats, and stats always stay within 0..max.
Normal game situations (not enough fuel, a full hold) return False; programming
mistakes (negative or non-whole amounts) raise an error at once, so a bug is
caught where it happens instead of silently corrupting the ship.

SHIP_TYPES holds the five ships the player can choose from; each type has its
own model, colour, description and stats.
"""


def check_amount(value, minimum=0):
    """Raise an error unless value is a whole number of at least `minimum`."""
    # bool is a subclass of int in Python, so reject it explicitly
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"Amount must be a whole number, got {value!r}")
    if value < minimum:
        raise ValueError(f"Amount must be at least {minimum}, got {value}")


# The ships the player can choose from, in menu order (stats are starting values to balance)
SHIP_TYPES = {
    "explorer": {
        "name": "Explorer",
        "model": "EX-1 Pathfinder",
        "color": "#4cc9f0",
        "description": "Balanced in every way: a solid choice for a first voyage.",
        "stats": {"max_fuel": 100, "max_energy": 100, "max_hull": 100, "cargo_capacity": 50},
    },

    "freighter": {
        "name": "Freighter",
        "model": "FR-9 Atlas",
        "color": "#f4a261",
        "description": "A huge cargo hold and a tough hull, but a small fuel tank limits its range.",
        "stats": {"max_fuel": 80, "max_energy": 100, "max_hull": 120, "cargo_capacity": 90},
    },

    "scout": {
        "name": "Scout",
        "model": "SC-3 Swift",
        "color": "#06d6a0",
        "description": "The biggest fuel tank for long trips, but a fragile hull and a tiny hold.",
        "stats": {"max_fuel": 130, "max_energy": 90, "max_hull": 70, "cargo_capacity": 30},
    },

    "juggernaut": {
        "name": "Juggernaut",
        "model": "JG-7 Bastion",
        "color": "#e63946",
        "description": "Heavy armour shrugs off hazards and meteors, but low energy limits scanning and mining.",
        "stats": {"max_fuel": 90, "max_energy": 70, "max_hull": 160, "cargo_capacity": 40},
    },
    
    "prospector": {
        "name": "Prospector",
        "model": "PR-5 Drill",
        "color": "#9b5de5",
        "description": "Extra energy for scanning and mining and a roomy hold, but light armour.",
        "stats": {"max_fuel": 90, "max_energy": 150, "max_hull": 80, "cargo_capacity": 70},
    },
}


class Spaceship:
    """The player's ship: fuel, energy, hull, cargo, credits and location."""

    def __init__(self, name, ship_type="explorer"):
        """Create a ship of one of the SHIP_TYPES, with full stats."""
        if ship_type not in SHIP_TYPES:
            raise ValueError(f"Unknown ship type {ship_type!r}; choose one of {list(SHIP_TYPES)}")
        stats = SHIP_TYPES[ship_type]["stats"]
        for maximum in stats.values():
            check_amount(maximum, minimum=1)
        self.name = name
        self.ship_type = ship_type    # key into SHIP_TYPES
        self.max_fuel = stats["max_fuel"]
        self.max_energy = stats["max_energy"]
        self.max_hull = stats["max_hull"]
        self.cargo_capacity = stats["cargo_capacity"]

        self.fuel = self.max_fuel
        self.energy = self.max_energy
        self.hull = self.max_hull
        self.cargo = {}               # item name -> quantity
        self.cargo_used = 0           # running total, so the hold is never re-added
        self.credits = 0
        self.location = None          # the Planet the ship is on
        self.planets_visited = set()  # planet names; a set makes "visited?" checks instant

    # ---------------- Location and travel ----------------

    def dock(self, planet):
        """Put the ship on a planet and record the visit."""
        self.location = planet
        self.planets_visited.add(planet.name)

    def can_afford(self, cost):
        """True if there is enough fuel for a trip."""
        check_amount(cost)
        return self.fuel >= cost

    def travel(self, planet):
        """Fly to a planet; False if already there or short of fuel."""
        if planet is self.location or not self.can_afford(planet.travel_cost):
            return False
        self.fuel -= planet.travel_cost
        self.dock(planet)
        return True

    # ---------------- Fuel, energy and hull ----------------

    def refuel(self, amount):
        """Add fuel, capped at the maximum."""
        check_amount(amount)
        self.fuel = min(self.max_fuel, self.fuel + amount)

    def lose_fuel(self, amount):
        """Lose fuel to an event (takes what is left); returns the amount lost."""
        check_amount(amount)
        lost = min(amount, self.fuel)
        self.fuel -= lost
        return lost

    def use_energy(self, amount):
        """Spend energy on an action the player chose; False if there is not enough."""
        check_amount(amount)
        if amount > self.energy:
            return False
        self.energy -= amount
        return True

    def lose_energy(self, amount):
        """Lose energy to an event (takes what is left); returns the amount lost."""
        check_amount(amount)
        lost = min(amount, self.energy)
        self.energy -= lost
        return lost

    def recharge(self, amount):
        """Restore energy, capped at the maximum."""
        check_amount(amount)
        self.energy = min(self.max_energy, self.energy + amount)

    def damage(self, amount):
        """Reduce the hull, never below 0."""
        check_amount(amount)
        self.hull = max(0, self.hull - amount)

    def repair(self, amount):
        """Repair the hull, capped at the maximum."""
        check_amount(amount)
        self.hull = min(self.max_hull, self.hull + amount)

    # ---------------- Cargo ----------------

    def cargo_space_left(self):
        """Free space left in the hold."""
        return self.cargo_capacity - self.cargo_used

    def add_cargo(self, item, qty):
        """Store items; False if they do not fit."""
        check_amount(qty, minimum=1)
        if qty > self.cargo_space_left():
            return False
        self.cargo[item] = self.cargo.get(item, 0) + qty
        self.cargo_used += qty
        return True

    def remove_cargo(self, item, qty):
        """Remove items; False if the ship does not carry that many."""
        check_amount(qty, minimum=1)
        if not self.has_cargo(item, qty):
            return False
        self.cargo[item] -= qty
        if self.cargo[item] == 0:
            del self.cargo[item]   # drop empty entries
        self.cargo_used -= qty
        return True

    def has_cargo(self, item, qty=1):
        """True if the ship carries at least qty of an item."""
        check_amount(qty, minimum=1)
        return self.cargo.get(item, 0) >= qty

    # ---------------- Credits ----------------

    def earn(self, amount):
        """Add credits (rewards, events)."""
        check_amount(amount)
        self.credits += amount

    def spend(self, amount):
        """Pay credits; False if the ship cannot afford it."""
        check_amount(amount)
        if amount > self.credits:
            return False
        self.credits -= amount
        return True

    # ---------------- State checks ----------------

    def is_destroyed(self):
        """Lose condition: hull at 0."""
        return self.hull == 0

    def is_stranded(self, cheapest_trip_cost):
        """Lose condition: not enough fuel for even the cheapest trip."""
        return not self.can_afford(cheapest_trip_cost)

    def status(self):
        """Raw numbers for the front ends (they decide how to display them)."""
        info = SHIP_TYPES[self.ship_type]
        return {
            "name": self.name,
            "ship_type": info["name"], "model": info["model"], "color": info["color"],
            "fuel": self.fuel, "max_fuel": self.max_fuel,
            "energy": self.energy, "max_energy": self.max_energy,
            "hull": self.hull, "max_hull": self.max_hull,
            "cargo": dict(self.cargo),   # a copy, so callers cannot change the hold
            "cargo_used": self.cargo_used, "cargo_capacity": self.cargo_capacity,
            "credits": self.credits,
            "location": self.location.name if self.location else None,
        }
