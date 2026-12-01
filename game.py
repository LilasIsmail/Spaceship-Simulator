# game.py - the Game class: holds the game state and runs each player action.
# Both front ends (gui.py and ui.py) create one Game and call its methods.
# Every action returns a list of messages to display; 
# Game never prints, reads input or opens windows, and changes the ship only through its methods.

import random

from ship import Spaceship
from planet import load_planets
from mission import load_missions
from events import EventSystem

# Starting values to rebalance later
STARTING_CREDITS = 50
EXPLORE_ENERGY_COST = 5
FUEL_PRICE = 1     # credits per fuel unit at the home station
REPAIR_PRICE = 2   # credits per hull point at the home station


class Game:
    # One play-through: the ship, planets, missions, turn and event counters

    # Set up a new game; a fixed seed makes hazards and events repeatable (tests, demo)
    def __init__(self, ship_name="Nova", seed=None):
        self.rng = random.Random(seed)
        self.ship = Spaceship(ship_name)
        self.ship.earn(STARTING_CREDITS)
        self.planets = load_planets()                                     # list: menu order
        self.planets_by_name = {p.name.lower(): p for p in self.planets}  # dict: one-step lookup
        self.home = self.planets[0]   # first planet = home base with the station
        self.missions = load_missions()
        self.events = EventSystem(self.rng)   # shares the seeded generator
        self.turn = 0
        self.events_survived = 0      # needed by "survive" missions
        self.ship.dock(self.home)

    # Information for the front ends

    # Ship stats plus the game counters
    def status(self):
        return {**self.ship.status(), "turn": self.turn, "events_survived": self.events_survived}

    # Planets the player can fly to, with their cost and whether the trip is affordable
    def destinations(self):
        return [
            {"planet": p, "cost": p.travel_cost, "affordable": self.ship.can_afford(p.travel_cost)}
            for p in self.planets if p is not self.ship.location
        ]

    # True when the ship is at the home station (refuel and repair available)
    def at_station(self):
        return self.ship.location is self.home

    # Player actions (each returns a list of messages) 

    # Fly to a planet, then apply its hazard and maybe a random event
    def travel(self, planet_name):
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

        # Hazard on arrival
        hazard_message = planet.hazard_check(self.ship, self.rng)
        if hazard_message:
            messages.append(hazard_message)

        # Random event during the trip; it counts as survived if the ship is still intact
        event_message = self.events.roll(self.ship)
        if event_message:
            messages.append(event_message)
            if not self.ship.is_destroyed():
                self.events_survived += 1

        return messages + self._complete_missions()

    # Scan the current planet's resources (costs energy)
    def explore(self):
        if not self.ship.use_energy(EXPLORE_ENERGY_COST):
            return ["Not enough energy to explore. Recharge at the home station."]
        planet = self.ship.location
        resources = planet.available_resources()
        if not resources:
            return [f"You scan {planet.name}, but there is nothing to mine."]
        found = ", ".join(f"{qty} {item}" for item, qty in resources.items())
        return [f"You scan {planet.name} and find: {found}."]

    # Mine an amount of a resource here (Planet.mine checks stock, cargo space and energy)
    def mine(self, resource, amount):
        if not self.ship.location.mine(self.ship, resource, amount):
            return [f"Could not mine {amount} {resource}. Check the planet's resources, "
                    "your cargo space and your energy."]
        return [f"You mine {amount} {resource}."] + self._complete_missions()

    # Refuel (also recharges energy) or repair; only at the home station
    def use_station(self, service):
        if not self.at_station():
            return [f"There is no station here. Return to {self.home.name}."]
        if service == "refuel":
            qty = self._buy(self.ship.max_fuel - self.ship.fuel, FUEL_PRICE)
            self.ship.refuel(qty)
            self.ship.recharge(self.ship.max_energy)
            return [f"Bought {qty} fuel for {qty * FUEL_PRICE} credits. Energy recharged."]
        if service == "repair":
            qty = self._buy(self.ship.max_hull - self.ship.hull, REPAIR_PRICE)
            self.ship.repair(qty)
            return [f"Repaired {qty} hull for {qty * REPAIR_PRICE} credits."]
        return [f"Unknown station service: {service}."]

    # ---------------- Internal helpers ----------------

    # Hand in every mission whose goal is met (Mission.complete skips finished ones)
    def _complete_missions(self):
        messages = []
        for mission in self.missions:
            message = mission.complete(self.ship, self.ship.location.name,
                                       self.ship.planets_visited, self.events_survived)
            if message:
                messages.append(message)
        return messages

    # Pay for as many units as needed and affordable; returns the units bought
    def _buy(self, needed, price):
        qty = min(needed, self.ship.credits // price)
        self.ship.spend(qty * price)
        return qty

    # ---------------- End-of-game checks (run after every action) ----------------

    # Lowest fuel cost of any trip from the current planet
    def cheapest_trip_cost(self):
        return min(p.travel_cost for p in self.planets if p is not self.ship.location)

    # 'win', 'lose' or None (game continues)
    def check_game_over(self):
        if self.ship.is_destroyed():
            return "lose"
        # Stranded only counts if fuel cannot be bought here
        if self.ship.is_stranded(self.cheapest_trip_cost()):
            if not (self.at_station() and self.ship.credits >= FUEL_PRICE):
                return "lose"
        # Win needs at least one mission (all() of an empty list is True)
        if self.missions and all(m.done for m in self.missions):
            return "win"
        return None

    # Exploration progress for the progress screen
    def progress(self):
        return {
            "planets_visited": len(self.ship.planets_visited),
            "planets_total": len(self.planets),
            "missions_done": sum(m.done for m in self.missions),
            "missions_total": len(self.missions),
            "turns": self.turn,
        }