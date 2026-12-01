# main.py - starts the game and runs it in the console (terminal).
# ConsoleApp is the only place that prints or reads input; all game rules live in Game
# which returns messages for ConsoleApp to show.

import argparse

from game import Game

BAR_WIDTH = 20   # characters in a stat bar


class ConsoleApp:
    # Text front end: shows the game state, menus and messages, and reads choices

    # Keep a reference to the game being played
    def __init__(self, game):
        self.game = game

    # Main loop

    # Play turns until the game is won, lost or the player quits
    def run(self):
        print(f"\nWelcome aboard the {self.game.ship.name}! "
              "Complete every mission without losing your ship.")
        while (result := self.game.check_game_over()) is None:
            self.show_status()
            actions = self.available_actions()
            for number, (label, _) in enumerate(actions, start=1):
                print(f"  {number}. {label}")
            print("  0. Quit")
            choice = self.ask_number("Choose an action: ", 0, len(actions))
            if choice == 0:
                result = "quit"
                break
            _, handler = actions[choice - 1]
            self.show_messages(handler())
        self.show_ending(result)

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

    # ---------------- Input and output helpers ----------------

    # Keep asking until the player types a whole number between low and high
    def ask_number(self, prompt, low, high):
        while True:
            text = input(prompt).strip()
            if text.lstrip("-").isdigit() and low <= int(text) <= high:
                return int(text)
            print(f"  Please enter a number from {low} to {high}.")

    # Print a list of messages returned by the game
    def show_messages(self, messages):
        print()
        for message in messages:
            print(f"  > {message}")

    # A text bar such as [##########----------] 50/100
    def bar(self, value, maximum):
        filled = round(BAR_WIDTH * value / maximum)
        return f"[{'#' * filled}{'-' * (BAR_WIDTH - filled)}] {value}/{maximum}"

    # Show the ship's stats at the start of each turn
    def show_status(self):
        s = self.game.status()
        cargo = ", ".join(f"{qty} {item}" for item, qty in s["cargo"].items()) or "empty"
        print(f"\n=== Turn {s['turn']} | {s['location']} | {s['credits']} credits ===")
        print(f"  Fuel   {self.bar(s['fuel'], s['max_fuel'])}")
        print(f"  Energy {self.bar(s['energy'], s['max_energy'])}")
        print(f"  Hull   {self.bar(s['hull'], s['max_hull'])}")
        print(f"  Cargo  {s['cargo_used']}/{s['cargo_capacity']}: {cargo}")

    # ---------------- Menus (each returns a list of messages) ----------------

    # Choose a destination; trips the ship cannot afford are marked
    def travel_menu(self):
        options = self.game.destinations()
        for number, option in enumerate(options, start=1):
            note = "" if option["affordable"] else "  (not enough fuel)"
            print(f"  {number}. {option['planet'].name} - {option['cost']} fuel{note}")
        choice = self.ask_number("Fly to (0 = cancel): ", 0, len(options))
        if choice == 0:
            return ["Trip cancelled."]
        return self.game.travel(options[choice - 1]["planet"].name)

    # Choose a resource and an amount that fits both the planet's stock and the hold
    def mine_menu(self):
        resources = list(self.game.ship.location.available_resources().items())
        if not resources:
            return ["There is nothing to mine here."]
        for number, (item, stock) in enumerate(resources, start=1):
            print(f"  {number}. {item} ({stock} left)")
        choice = self.ask_number("Mine (0 = cancel): ", 0, len(resources))
        if choice == 0:
            return ["Mining cancelled."]
        item, stock = resources[choice - 1]
        most = min(stock, self.game.ship.cargo_space_left())
        if most == 0:
            return ["Your cargo hold is full."]
        amount = self.ask_number(f"How much {item}? (1-{most}): ", 1, most)
        return self.game.mine(item, amount)

    # Choose a station service
    def station_menu(self):
        print("  1. Refuel (also recharges energy)\n  2. Repair hull")
        choice = self.ask_number("Service (0 = cancel): ", 0, 2)
        if choice == 0:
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

    # ---------------- Ending ----------------

    # Final screen for a win, a loss or quitting
    def show_ending(self, result):
        endings = {
            "win": "Every mission is complete. You win!",
            "lose": "Your journey ends here. Game over.",
            "quit": "You leave the game. Safe travels!",
        }
        print(f"\n=== {endings[result]} ===")
        self.show_messages(self.progress_report())


# Read the optional seed, create the game and start the console app
def main():
    parser = argparse.ArgumentParser(description="Space exploration game")
    parser.add_argument("--seed", type=int, help="fixed random seed for a repeatable game")
    args = parser.parse_args()
    try:
        ConsoleApp(Game(seed=args.seed)).run()
    except (KeyboardInterrupt, EOFError):   # Ctrl+C or closed input ends the game cleanly
        print("\nGame closed.")


# Run only when started directly (not when imported by tests or the GUI)
if __name__ == "__main__":
    main()