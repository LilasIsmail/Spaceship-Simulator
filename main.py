# main.py - starts the game and runs it in the console (terminal).
# ConsoleApp is the only place that prints or reads input; all game rules live in Game
# which returns messages for ConsoleApp to show.

import argparse

import ui
from game import Game

BAR_WIDTH = 20   # characters in a stat bar


class ConsoleApp:
    #connects the text screens in ui.py to the Game

    # Keep a reference to the game being played
    def __init__(self, game):
        self.game = game

    # Main loop

    # Play turns until the game is won, lost or the player quits
    def run(self):
        ui.show_title()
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

    # The actions for this turn as (label, handler); the station only appears at home
    def available_actions(self):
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

    # Show each message from the game, then wait so the player can read them
    def show_messages(self, messages):
        for message in messages:
            ui.show_message(message)
        ui.pause()

    # ---------------- Menus (each returns a list of messages) ----------------

    # Choose a destination with ui.choose_planet; None means the player stayed
    def travel_menu(self):
        planet = ui.choose_planet(self.game.planets, self.game.ship.location.name)
        if planet is None:
            return ["You stay where you are."]
        return self.game.travel(planet.name)

    # Choose a resource, then an amount that fits both the planet's stock and the hold
    def mine_menu(self):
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

    # Choose a station service
    def station_menu(self):
        choice = ui.show_menu(["Refuel (also recharges energy)", "Repair hull", "Cancel"])
        if choice == 3:
            return ["You leave the station."]
        return self.game.use_station("refuel" if choice == 1 else "repair")

    # List every mission with its status
    def mission_list(self):
        return [f"[{'x' if m.done else ' '}] {m.name}: {m.description} ({m.reward} credits)"
                for m in self.game.missions]

     # Summarise exploration progress
    def progress_report(self):
        p = self.game.progress()
        return [f"Planets visited: {p['planets_visited']}/{p['planets_total']}",
                f"Missions done: {p['missions_done']}/{p['missions_total']}",
                f"Turns played: {p['turns']}"]

    # Read the optional seed, create the game and start the console app
def main():
    parser = argparse.ArgumentParser(description="Space exploration game (console version)")
    parser.add_argument("--seed", type=int, help="fixed random seed for a repeatable game")
    args = parser.parse_args()
    try:
        ConsoleApp(Game(seed=args.seed)).run()
    except (KeyboardInterrupt, EOFError):   # Ctrl+C or closed input ends the game cleanly
        ui.show_message("Game closed.")

        # Run only when started directly (not when imported by tests)
if __name__ == "__main__":
    main()
    