"""Try the text screens from ui.py on their own: python3 demos/demo_ui.py

Uses the real Spaceship and small stand-in planets, so it runs without
planet.py or game.py.
"""

import sys
from pathlib import Path

# Started directly (python3 demos/demo_ui.py or VS Code's Run button): Python then only
# looks inside this file's folder, so add the project folder to find core/ and config/
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.ship import Spaceship
from interface import ui


class FakePlanet:
    """A stand-in planet with only the attributes the screens need."""

    def __init__(self, name, travel_cost, description):
        """Create a planet with a name, a fuel cost and a short description."""
        self.name = name
        self.travel_cost = travel_cost
        self.description = description


def main():
    """Show each screen once, using a ship that has flown to Ignis."""
    planets = [
        FakePlanet("Sea haven", 5, "A safe home station."),
        FakePlanet("Ignis", 15, "A volcanic planet."),
        FakePlanet("Glacia", 15, "An icy moon."),
    ]

    # Start at Sea haven, fly to Ignis, and pick up some water
    ship = Spaceship("Nova")
    ship.dock(planets[0])
    ship.travel(planets[1])
    ship.add_cargo("water", 5)

    ui.show_title()
    ui.show_status(ship, ship.location.name)
    choice = ui.show_menu(["Travel", "Explore", "Mine", "Quit"])
    ui.show_message(f"You picked option {choice}.")
    planet = ui.choose_planet(planets, ship.location.name)
    ui.show_message(f"Destination: {planet.name}" if planet else "You stayed put.")
    ui.show_ending(True, ship)


if __name__ == "__main__":
    main()
