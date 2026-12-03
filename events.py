"""Random events that can happen during a trip.

RandomEvent describes one kind of event; EventSystem decides IF an event happens
after a trip and WHICH one (weighted), then applies it. Effects change the ship
only through its methods and return a message for the front end; nothing here
prints.
"""

import random

# Chance of an event after each trip (starting value to tune)
EVENT_CHANCE = 0.30

# Items a derelict ship can hold (names must exist in data.RESOURCES)
SALVAGE = ("metals", "water", "food", "supplies")


# Effects: each changes the ship and returns a message

def meteor_shower(ship, amount, rng):
    """Meteor shower: hull damage."""
    ship.damage(amount)
    return f"Meteor shower! The hull takes {amount} damage."


def solar_flare(ship, amount, rng):
    """Solar flare: energy drain."""
    lost = ship.lose_energy(amount)
    return f"Solar flare! Your systems lose {lost} energy."


def fuel_leak(ship, amount, rng):
    """Fuel leak: fuel loss."""
    lost = ship.lose_fuel(amount)
    return f"Fuel leak! You lose {lost} fuel."


def pirate_ambush(ship, amount, rng):
    """Pirate ambush: pirates take credits (never more than the ship has)."""
    stolen = min(amount, ship.credits)
    ship.spend(stolen)
    return f"Pirate ambush! They steal {stolen} credits."


def derelict_ship(ship, amount, rng):
    """Derelict ship: free cargo, if it fits."""
    item = rng.choice(SALVAGE)
    if ship.add_cargo(item, amount):
        return f"You find a derelict ship and salvage {amount} {item}."
    return f"You find a derelict ship with {amount} {item}, but your hold is full."


def friendly_trader(ship, amount, rng):
    """Friendly trader: free credits."""
    ship.earn(amount)
    return f"A friendly trader pays you {amount} credits for news from your travels."


# ---------------- Classes ----------------

class RandomEvent:
    """One kind of event: its name, how common it is, its strength range and its effect."""

    def __init__(self, name, weight, min_amount, max_amount, effect):
        """Store the event's settings."""
        self.name = name
        self.weight = weight          # higher = picked more often
        self.min_amount = min_amount
        self.max_amount = max_amount
        self.effect = effect          # function(ship, amount, rng) -> message

    def apply(self, ship, rng):
        """Roll the strength and apply the effect; returns its message."""
        amount = rng.randint(self.min_amount, self.max_amount)
        return self.effect(ship, amount, rng)


# The default event table: a tuple, since it is fixed (weights and ranges are starting values to tune)
DEFAULT_EVENTS = (
    RandomEvent("Meteor shower",   25, 5,  15, meteor_shower),
    RandomEvent("Solar flare",     20, 10, 20, solar_flare),
    RandomEvent("Fuel leak",       15, 5,  12, fuel_leak),
    RandomEvent("Pirate ambush",   10, 10, 30, pirate_ambush),
    RandomEvent("Derelict ship",   15, 3,  8,  derelict_ship),
    RandomEvent("Friendly trader", 15, 10, 30, friendly_trader),
)


class EventSystem:
    """Decides after each trip whether an event happens and which one."""

    def __init__(self, rng=None, chance=EVENT_CHANCE, events=DEFAULT_EVENTS):
        """Share the game's random generator so a seed makes events repeatable."""
        self.rng = rng or random.Random()
        self.chance = chance
        self.events = events
        self.weights = [event.weight for event in events]   # built once, same order as events

    def roll(self, ship):
        """Maybe trigger one event on the ship; returns its message, or None on a quiet trip."""
        if self.rng.random() >= self.chance:
            return None
        event = self.rng.choices(self.events, weights=self.weights)[0]
        return event.apply(ship, self.rng)
