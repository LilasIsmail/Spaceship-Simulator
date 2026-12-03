# ship.py - the Spaceship class: the player's ship and its stats.
# Rules:
# - Only these methods change ship stats; stats always stay within 0..max.
# - Normal game situations (not enough fuel, full hold) return False.
# - Programming mistakes (negative or non-whole amounts) raise an error at once,
#   so a bug is caught where it happens instead of silently corrupting the ship.


# Raise an error unless value is a whole number of at least `minimum`
def check_amount(value, minimum=0):
    # bool is a subclass of int in Python, so reject it explicitly
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"Amount must be a whole number, got {value!r}")
    if value < minimum:
        raise ValueError(f"Amount must be at least {minimum}, got {value}")


class Spaceship:
    # The player's ship: fuel, energy, hull, cargo, credits and location

    # Create a ship with full stats; the maximums let ship types differ
    def __init__(self, name, max_fuel=100, max_energy=100, max_hull=100, cargo_capacity=50):
        for maximum in (max_fuel, max_energy, max_hull, cargo_capacity):
            check_amount(maximum, minimum=1)
        self.name = name
        self.max_fuel = max_fuel
        self.max_energy = max_energy
        self.max_hull = max_hull
        self.cargo_capacity = cargo_capacity

        self.fuel = max_fuel
        self.energy = max_energy
        self.hull = max_hull
        self.cargo = {}               # item name -> quantity
        self.cargo_used = 0           # running total, so the hold is never re-added
        self.credits = 0
        self.location = None          # the Planet the ship is on
        self.planets_visited = set()  # planet names; a set makes "visited?" checks instant

    # ---------------- Location and travel ----------------

    # Put the ship on a planet and record the visit
    def dock(self, planet):
        self.location = planet
        self.planets_visited.add(planet.name)

    # True if there is enough fuel for a trip
    def can_afford(self, cost):
        check_amount(cost)
        return self.fuel >= cost

    # Fly to a planet; False if already there or short of fuel
    def travel(self, planet):
        if planet is self.location or not self.can_afford(planet.travel_cost):
            return False
        self.fuel -= planet.travel_cost
        self.dock(planet)
        return True

    # ---------------- Fuel, energy and hull ----------------

    # Add fuel, capped at the maximum
    def refuel(self, amount):
        check_amount(amount)
        self.fuel = min(self.max_fuel, self.fuel + amount)

    # Lose fuel to an event (takes what is left); returns the amount lost
    def lose_fuel(self, amount):
        check_amount(amount)
        lost = min(amount, self.fuel)
        self.fuel -= lost
        return lost

    # Spend energy on an action the player chose; False if there is not enough
    def use_energy(self, amount):
        check_amount(amount)
        if amount > self.energy:
            return False
        self.energy -= amount
        return True

    # Lose energy to an event (takes what is left); returns the amount lost
    def lose_energy(self, amount):
        check_amount(amount)
        lost = min(amount, self.energy)
        self.energy -= lost
        return lost

    # Restore energy, capped at the maximum
    def recharge(self, amount):
        check_amount(amount)
        self.energy = min(self.max_energy, self.energy + amount)

    # Reduce the hull, never below 0
    def damage(self, amount):
        check_amount(amount)
        self.hull = max(0, self.hull - amount)

    # Repair the hull, capped at the maximum
    def repair(self, amount):
        check_amount(amount)
        self.hull = min(self.max_hull, self.hull + amount)

    # ---------------- Cargo ----------------

    # Free space left in the hold
    def cargo_space_left(self):
        return self.cargo_capacity - self.cargo_used

    # Store items; False if they do not fit
    def add_cargo(self, item, qty):
        check_amount(qty, minimum=1)
        if qty > self.cargo_space_left():
            return False
        self.cargo[item] = self.cargo.get(item, 0) + qty
        self.cargo_used += qty
        return True

    # Remove items; False if the ship does not carry that many
    def remove_cargo(self, item, qty):
        check_amount(qty, minimum=1)
        if not self.has_cargo(item, qty):
            return False
        self.cargo[item] -= qty
        if self.cargo[item] == 0:
            del self.cargo[item]   # drop empty entries
        self.cargo_used -= qty
        return True

    # True if the ship carries at least qty of an item
    def has_cargo(self, item, qty=1):
        check_amount(qty, minimum=1)
        return self.cargo.get(item, 0) >= qty

    # ---------------- Credits ----------------

    # Add credits (rewards, events)
    def earn(self, amount):
        check_amount(amount)
        self.credits += amount

    # Pay credits; False if the ship cannot afford it
    def spend(self, amount):
        check_amount(amount)
        if amount > self.credits:
            return False
        self.credits -= amount
        return True

    # ---------------- State checks ----------------

    # Lose condition: hull at 0
    def is_destroyed(self):
        return self.hull == 0

    # Lose condition: not enough fuel for even the cheapest trip
    def is_stranded(self, cheapest_trip_cost):
        return not self.can_afford(cheapest_trip_cost)

    # Raw numbers for the front ends (they decide how to display them)
    def status(self):
        return {
            "name": self.name,
            "fuel": self.fuel, "max_fuel": self.max_fuel,
            "energy": self.energy, "max_energy": self.max_energy,
            "hull": self.hull, "max_hull": self.max_hull,
            "cargo": dict(self.cargo),   # a copy, so callers cannot change the hold
            "cargo_used": self.cargo_used, "cargo_capacity": self.cargo_capacity,
            "credits": self.credits,
            "location": self.location.name if self.location else None,
        }