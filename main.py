"""Start the console (terminal) version of the game.

ConsoleApp decides what to ask and which Game method to call; ui.py does all the
printing and reading, and Game holds all the rules.

Run: python main.py            (normal game)
     python main.py --seed 42  (repeatable hazards and events, for the demo)
"""

import argparse

from interface import ui
from core.game import Game


class ConsoleApp:
    """Connects the text screens in ui.py to the Game."""

    def __init__(self, game):
        """Keep a reference to the game being played."""
        self.game = game

    # Main loop

    def run(self):
        """Play turns until the game is won, lost or the player quits."""
        while (result := self.game.check_game_over()) is None:

            ui.show_status(self.game.ship, self.game.ship.location.name)
            actions = self.available_actions()

            labels = [label for label, _ in actions] + ["Quit"]
            choice = ui.show_menu(labels)

            if choice == len(labels):   # the last option is Quit
                ui.show_message("You left the game. Safe travels!")
                return
            _, handler = actions[choice - 1]

            self.show_messages(handler())
        ui.show_ending(result == "win", self.game.ship)

    def available_actions(self):
        """The actions for this turn as (label, handler); the station only appears at home."""
        actions = [
            ("Travel", self.travel_menu),
            ("Explore planet", self.game.explore),
            ("Mine resources", self.mine_menu),
        ]

        if self.game.at_station():
            actions.append(("Use station (refuel / repair)", self.station_menu))
        actions += [
            ("View missions", self.mission_list),
            ("View progress", self.progress_report),
        ]
        return actions

    def show_messages(self, messages):
        """Show each message from the game, then wait so the player can read them."""
        for message in messages:
            ui.show_message(message)
        ui.pause()

    # ---------------- Menus (each returns a list of messages) ----------------

    def travel_menu(self):
        """Choose a destination with ui.choose_planet; None means the player stayed."""
        planet = ui.choose_planet(self.game.planets, self.game.ship.location.name)
        if planet is None:
            return ["You stay where you are."]
        return self.game.travel(planet.name)

    def mine_menu(self):
        """Choose a resource, then an amount that fits both the planet's stock and the hold."""
        resources = list(self.game.ship.location.available_resources().items())
        if not resources:
            return ["There is nothing to mine here."]
        labels = [f"{item} ({stock} left)" for item, stock in resources] + ["Cancel"]
        choice = ui.show_menu(labels)
        if choice == len(labels):
            return ["Mining cancelled."]
        item, stock = resources[choice - 1]
        most = min(stock, self.game.ship.cargo_space_left())
        if most == 0:
            return ["Your cargo hold is full."]
        amount = ui.ask_number(f"How much {item}?", 1, most)
        return self.game.mine(item, amount)

    def station_menu(self):
        """Choose a station service."""
        choice = ui.show_menu(["Refuel (also recharges energy)", "Repair hull", "Cancel"])
        if choice == 3:
            return ["You leave the station."]
        return self.game.use_station("refuel" if choice == 1 else "repair")

    def mission_list(self):
        """List every mission with its status."""
        return [f"[{'x' if m.done else ' '}] {m.name}: {m.description} ({m.reward} credits)"
                for m in self.game.missions]

    def progress_report(self):
        """Summarise exploration progress."""
        p = self.game.progress()
        return [f"Planets visited: {p['planets_visited']}/{p['planets_total']}",
                f"Missions done: {p['missions_done']}/{p['missions_total']}",
                f"Turns played: {p['turns']}"]


def choose_ship():
    """Show the ship types with what makes each one unique, and return the chosen key."""
    options = Game.ship_options()
    ui.show_message("Choose your ship:")
    labels = [f"{o['name']} ({o['model']}) - {o['description']}" for o in options]
    return options[ui.show_menu(labels) - 1]["key"]


def main():
    """Read the optional seed, let the player choose a ship, then start the console app."""
    parser = argparse.ArgumentParser(description="Space exploration game (console version)")
    parser.add_argument("--seed", type=int, help="fixed random seed for a repeatable game")
    args = parser.parse_args()
    try:
        ui.show_title()
        ConsoleApp(Game(ship_type=choose_ship(), seed=args.seed)).run()
    except (KeyboardInterrupt, EOFError):   # Ctrl+C or closed input ends the game cleanly
        ui.show_message("Game closed.")


# Run only when started directly (not when imported by tests)
if __name__ == "__main__":
    main()
