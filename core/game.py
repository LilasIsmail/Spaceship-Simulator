"""The Game class: holds the game state and runs each player action.

Both front ends (main.py for the console, gui.py for the window) create one Game
and call its methods. Every action returns a list of messages to display; Game
never prints, reads input or opens windows, and changes the ship only through
its methods.
"""

import random

from core.ship import Spaceship, SHIP_TYPES
from core.planet import load_planets
from core.mission import load_missions
from core.events import EventSystem

# Starting values to rebalance later
STARTING_CREDITS = 50
EXPLORE_ENERGY_COST = 5
FUEL_PRICE = 1     # credits per fuel unit at the home station
REPAIR_PRICE = 2   # credits per hull point at the home station

# Ship naming rules
DEFAULT_SHIP_NAME = "Nova"
MAX_SHIP_NAME_LENGTH = 20


def clean_ship_name(name):
    """Return a tidy ship name: extra spaces removed, at most MAX_SHIP_NAME_LENGTH characters.

    An empty or blank name falls back to DEFAULT_SHIP_NAME, so whatever the player
    types, the game always gets a usable name.
    """
    if not isinstance(name, str):
        raise TypeError(f"Ship name must be text, got {name!r}")
    # split() with no argument also removes tabs and line breaks
    cleaned = " ".join(name.split())[:MAX_SHIP_NAME_LENGTH].rstrip()
    return cleaned or DEFAULT_SHIP_NAME


class Game:
    """One play-through: the ship, planets, missions, turn and event counters.

    A turn is one player action that the game carries out: a trip, a scan, a
    mining run or a station service that changes something. Refused actions
    (for example, not enough fuel) and information screens do not use a turn.
    """

    def __init__(self, ship_type="explorer", ship_name=DEFAULT_SHIP_NAME, seed=None):
        """Set up a new game with the chosen ship type and name.

        A fixed seed makes hazards and events repeatable (tests, demo).
        """
        self.rng = random.Random(seed)
        self.ship = Spaceship(clean_ship_name(ship_name), ship_type)
        self.ship.earn(STARTING_CREDITS)
        self.planets = load_planets()                                     # list: menu order
        self.planets_by_name = {p.name.lower(): p for p in self.planets}  # dict: one-step lookup
        self.home = self.planets[0]   # first planet = home base with the station
        self.missions = load_missions()
        self.events = EventSystem(self.rng)   # shares the seeded generator
        self.turn = 0
        self.events_survived = 0      # needed by "survive" missions
        self.ship.dock(self.home)

    # ---------------- Information for the front ends ----------------

    @staticmethod
    def ship_options():
        """Return the ships the player can choose from, in menu order, for the start screen.

        Each entry has the key to pass to Game(ship_type=...), plus the ship's name,
        model, colour, description and stats.
        """
        return [{**info, "key": key, "stats": dict(info["stats"])}   # copies, so callers cannot change the table
                for key, info in SHIP_TYPES.items()]

    def status(self):
        """Return the ship's stats plus the game counters."""
        return {**self.ship.status(), "turn": self.turn, "events_survived": self.events_survived}

    def destinations(self):
        """Return the planets the player can fly to, with their cost and whether the trip is affordable."""
        return [
            {"planet": p, "cost": p.travel_cost, "affordable": self.ship.can_afford(p.travel_cost)}
            for p in self.planets if p is not self.ship.location
        ]

    def at_station(self):
        """Return True when the ship is at the home station (refuel and repair available)."""
        return self.ship.location is self.home

    def max_mine_amount(self, resource):
        """Return the most of a resource the player can mine here (planet stock or free cargo space)."""
        stock = self.ship.location.available_resources().get(resource, 0)
        return min(stock, self.ship.cargo_space_left())

    # ---------------- Player actions (each returns a list of messages) ----------------

    def travel(self, planet_name):
        """Fly to a planet, then apply its hazard and maybe a random event.

        Nothing more happens to a ship that is destroyed on the way: no further
        event, no "survived" count and no mission completion.
        """
        planet = self.planets_by_name.get(planet_name.lower())
        if planet is None:
            return [f"There is no planet called {planet_name}."]
        if planet is self.ship.location:
            return [f"You are already on {planet.name}."]
        if not self.ship.travel(planet):
            return [f"Not enough fuel to reach {planet.name} "
                    f"(needs {planet.travel_cost}, you have {self.ship.fuel})."]

        self.turn += 1
        messages = [f"You arrive at {planet.name}. {planet.description}"]

        # Hazard on arrival; a destroyed ship stops here
        hazard_message = planet.hazard_check(self.ship, self.rng)
        if hazard_message:
            messages.append(hazard_message)
        if self.ship.is_destroyed():
            return messages

        # Random event during the trip; it counts as survived only if the ship is still intact
        event_message = self.events.roll(self.ship)
        if event_message:
            messages.append(event_message)
            if self.ship.is_destroyed():
                return messages
            self.events_survived += 1

        return messages + self._complete_missions()

    def explore(self):
        """Scan the current planet's resources (costs energy and a turn)."""
        if not self.ship.use_energy(EXPLORE_ENERGY_COST):
            return ["Not enough energy to explore. Recharge at the home station."]
        self.turn += 1
        planet = self.ship.location
        resources = planet.available_resources()
        if not resources:
            return [f"You scan {planet.name}, but there is nothing to mine."]
        found = ", ".join(f"{qty} {item}" for item, qty in resources.items())
        return [f"You scan {planet.name} and find: {found}."]

    def mine(self, resource, amount):
        """Mine an amount of a resource here (Planet.mine checks stock, cargo space and energy)."""
        if not self.ship.location.mine(self.ship, resource, amount):
            return [f"Could not mine {amount} {resource}. Check the planet's resources, "
                    "your cargo space and your energy."]
        self.turn += 1
        return [f"You mine {amount} {resource}."] + self._complete_missions()

    def use_station(self, service):
        """Refuel (also recharges energy) or repair; only at the home station.

        The service uses a turn only when it changes something.
        """
        if not self.at_station():
            return [f"There is no station here. Return to {self.home.name}."]

        if service == "refuel":
            needed = self.ship.max_fuel - self.ship.fuel
            qty = self._buy(needed, FUEL_PRICE)
            self.ship.refuel(qty)
            recharged = self.ship.max_energy - self.ship.energy
            self.ship.recharge(recharged)
            if qty or recharged:
                self.turn += 1
            if needed == 0:
                bought = "Your fuel tank is already full."
            elif qty == 0:
                bought = "You cannot afford any fuel."
            else:
                bought = f"Bought {qty} fuel for {qty * FUEL_PRICE} credits."
            return [bought, "Energy recharged."]

        if service == "repair":
            needed = self.ship.max_hull - self.ship.hull
            qty = self._buy(needed, REPAIR_PRICE)
            self.ship.repair(qty)
            if needed == 0:
                return ["Your hull needs no repairs."]
            if qty == 0:
                return ["You cannot afford any repairs."]
            self.turn += 1
            return [f"Repaired {qty} hull for {qty * REPAIR_PRICE} credits."]

        return [f"Unknown station service: {service}."]

    # ---------------- Internal helpers ----------------

    def _complete_missions(self):
        """Hand in every mission whose goal is met (Mission.complete skips finished ones)."""
        messages = []
        for mission in self.missions:
            message = mission.complete(self.ship, self.ship.location.name,
                                       self.ship.planets_visited, self.events_survived)
            if message:
                messages.append(message)
        return messages

    def _buy(self, needed, price):
        """Pay for as many units as needed and affordable; return the units bought."""
        qty = min(needed, self.ship.credits // price)
        self.ship.spend(qty * price)
        return qty

    def _cheapest_trip_cost(self):
        """Return the lowest fuel cost of any trip from the current planet."""
        return min(p.travel_cost for p in self.planets if p is not self.ship.location)

    def _fuel_after_refuelling(self):
        """Return the fuel the ship would have after buying all the fuel its credits allow."""
        return min(self.ship.max_fuel, self.ship.fuel + self.ship.credits // FUEL_PRICE)

    # ---------------- End-of-game checks (run after every action) ----------------

    def lose_reason(self):
        """Return why the game is lost, as a message for the ending screen; None if it is not lost."""
        if self.ship.is_destroyed():
            return "Your hull was destroyed."
        cheapest = self._cheapest_trip_cost()
        if self.ship.is_stranded(cheapest):
            if not self.at_station():
                return f"You are stranded on {self.ship.location.name} without enough fuel to fly anywhere."
            # At home the player can buy fuel, but only a loss if even that cannot pay for a trip
            if self._fuel_after_refuelling() < cheapest:
                return "You are out of fuel and cannot afford enough to leave the station."
        return None

    def check_game_over(self):
        """Return 'win', 'lose' or None (the game continues)."""
        if self.lose_reason():
            return "lose"
        # Win needs at least one mission (all() of an empty list is True)
        if self.missions and all(m.done for m in self.missions):
            return "win"
        return None

    def progress(self):
        """Return exploration progress for the progress screen."""
        return {
            "planets_visited": len(self.ship.planets_visited),
            "planets_total": len(self.planets),
            "missions_done": sum(m.done for m in self.missions),
            "missions_total": len(self.missions),
            "turns": self.turn,
        }
