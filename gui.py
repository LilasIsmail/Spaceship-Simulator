# gui.py - the game's window version, built with Tkinter (part of Python, nothing to install).
# Like the console version, this file only shows things and reacts to clicks.
# All game rules live in Game (game.py): each button calls one Game method,
# and the Game returns a list of messages for the window to show.
#
# Game methods used here:
#   game.status()               ship stats plus turn and location
#   game.destinations()         planets to fly to, with cost and affordable
#   game.travel(planet_name)    list of messages
#   game.explore()              list of messages
#   game.mine(resource, amount) list of messages
#   game.at_station()           True at the home station
#   game.use_station(service)   "refuel" or "repair"; list of messages
#   game.missions, game.progress()
#   game.check_game_over()      "win", "lose" or None

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from game import Game


class GameWindow:
    # The main window: status at the top, buttons in the middle, message log at the bottom

    # Build the three parts of the window and show the starting state
    def __init__(self, root, game):
        self.root = root
        self.game = game

        root.title("Space Exploration Simulator")
        root.minsize(560, 480)

        self._build_status()
        self._build_buttons()
        self._build_log()

        self.refresh()
        self.log([f"Welcome aboard the {game.ship.name}! "
                  "Complete every mission without losing your ship."])

    # ---------------- Part 1: the status panel ----------------

    # Create the labels and bars that show the ship's stats
    def _build_status(self):
        frame = ttk.LabelFrame(self.root, text="Ship status", padding=10)
        frame.pack(fill="x", padx=10, pady=(10, 5))

        # Top line: ship name, location and turn
        self.title_label = ttk.Label(frame, font=("Helvetica", 14, "bold"))
        self.title_label.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))

        # One row per stat: a name, a bar and the numbers
        self.bars = {}
        self.numbers = {}
        for row, stat in enumerate(["fuel", "energy", "hull"], start=1):
            ttk.Label(frame, text=stat.capitalize(), width=8).grid(row=row, column=0, sticky="w")

            bar = ttk.Progressbar(frame, length=300, mode="determinate")
            bar.grid(row=row, column=1, sticky="we", padx=5, pady=2)
            self.bars[stat] = bar

            number = ttk.Label(frame, width=9)
            number.grid(row=row, column=2, sticky="e")
            self.numbers[stat] = number

        # Bottom lines: credits and cargo
        self.credits_label = ttk.Label(frame)
        self.credits_label.grid(row=4, column=0, columnspan=3, sticky="w", pady=(6, 0))

        self.cargo_label = ttk.Label(frame, wraplength=500)
        self.cargo_label.grid(row=5, column=0, columnspan=3, sticky="w")

        # Let the bar column stretch when the window gets wider
        frame.columnconfigure(1, weight=1)

    # Read the game's status and update every label, bar and button
    def refresh(self):
        s = self.game.status()

        self.title_label.config(text=f"{s['name']}  ·  {s['location']}  ·  Turn {s['turn']}")

        for stat in ["fuel", "energy", "hull"]:
            self.bars[stat].config(maximum=s["max_" + stat], value=s[stat])
            self.numbers[stat].config(text=f"{s[stat]}/{s['max_' + stat]}")

        self.credits_label.config(text=f"Credits: {s['credits']}")

        cargo = ", ".join(f"{qty} {item}" for item, qty in s["cargo"].items()) or "empty"
        self.cargo_label.config(text=f"Cargo ({s['cargo_used']}/{s['cargo_capacity']}): {cargo}")

    # ---------------- Part 2: the action buttons ----------------

    # Create one button per action
    def _build_buttons(self):
        frame = ttk.Frame(self.root, padding=(10, 5))
        frame.pack(fill="x")

        actions = [
            ("Travel", self.on_travel),
            ("Explore", lambda: self.run_action(self.game.explore)),
            ("Mine", self.on_mine),
            ("Station", self.on_station),
            ("Missions", self.on_missions),
            ("Progress", self.on_progress),
        ]

        self.buttons = {}
        for column, (text, command) in enumerate(actions):
            button = ttk.Button(frame, text=text, command=command)
            button.grid(row=0, column=column, sticky="we", padx=3)
            frame.columnconfigure(column, weight=1)
            self.buttons[text] = button

    # Run one Game action, then show its messages, update the screen and check for the end
    def run_action(self, action, *args):
        self.log(action(*args))
        self.refresh()
        self.check_game_over()

    # ---------------- Part 3: the message log ----------------

    # Create the scrolling box where game messages appear
    def _build_log(self):
        frame = ttk.LabelFrame(self.root, text="Log", padding=5)
        frame.pack(fill="both", expand=True, padx=10, pady=(5, 10))

        self.log_box = tk.Text(frame, height=12, wrap="word", state="disabled")
        scrollbar = ttk.Scrollbar(frame, command=self.log_box.yview)
        self.log_box.config(yscrollcommand=scrollbar.set)

        self.log_box.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    # Add a list of messages to the bottom of the log
    def log(self, messages):
        # The box is read-only, so unlock it briefly to add the lines
        self.log_box.config(state="normal")
        for message in messages:
            self.log_box.insert("end", f"> {message}\n")
        self.log_box.insert("end", "\n")
        self.log_box.config(state="disabled")
        self.log_box.see("end")

    # ---------------- Pop-up list for choosing one option ----------------

    # Show a small window with a list; on_choose(index) runs when the player picks one
    def choose_from_list(self, title, prompt, labels, on_choose):
        picker = tk.Toplevel(self.root)
        picker.title(title)
        picker.transient(self.root)   # keep it on top of the main window
        picker.grab_set()             # block the main window until it closes

        ttk.Label(picker, text=prompt, padding=10).pack()

        listbox = tk.Listbox(picker, width=55, height=len(labels))
        listbox.pack(padx=10)
        for label in labels:
            listbox.insert("end", label)
        listbox.selection_set(0)

        # Close the picker and pass the chosen index on
        def choose():
            chosen = listbox.curselection()
            if chosen:
                picker.destroy()
                on_choose(chosen[0])

        buttons = ttk.Frame(picker, padding=10)
        buttons.pack()
        ttk.Button(buttons, text="OK", command=choose).pack(side="left", padx=5)
        ttk.Button(buttons, text="Cancel", command=picker.destroy).pack(side="left", padx=5)
        listbox.bind("<Double-Button-1>", lambda event: choose())

        return picker

    # ---------------- Actions that need a choice ----------------

    # Travel: pick a destination; trips the ship cannot afford are marked
    def on_travel(self):
        options = self.game.destinations()
        labels = []
        for option in options:
            note = "" if option["affordable"] else "   (not enough fuel)"
            labels.append(f"{option['planet'].name}  -  {option['cost']} fuel{note}")

        self.choose_from_list(
            "Travel", "Where do you want to go?", labels,
            lambda i: self.run_action(self.game.travel, options[i]["planet"].name))

    # Mine: pick a resource, then an amount that fits the stock and the cargo hold
    def on_mine(self):
        resources = list(self.game.ship.location.available_resources().items())
        if not resources:
            self.log(["There is nothing to mine here."])
            return

        labels = [f"{item}  ({stock} left)" for item, stock in resources]

        # Second step: ask how much once a resource is chosen
        def ask_amount(index):
            item, stock = resources[index]
            most = min(stock, self.game.ship.cargo_space_left())
            if most == 0:
                self.log(["Your cargo hold is full."])
                return
            amount = simpledialog.askinteger(
                "Mine", f"How much {item}? (1-{most})",
                parent=self.root, minvalue=1, maxvalue=most, initialvalue=most)
            if amount is not None:   # None means the player pressed Cancel
                self.run_action(self.game.mine, item, amount)

        self.choose_from_list("Mine", "What do you want to mine?", labels, ask_amount)

    # Station: refuel or repair; away from home, explain where the station is
    def on_station(self):
        if not self.game.at_station():
            self.log([f"There is no station here. Travel back to {self.game.home.name} "
                      "to refuel or repair."])
            return

        services = ["refuel", "repair"]
        labels = ["Refuel (also recharges energy)", "Repair hull"]
        self.choose_from_list(
            "Station", "Which service do you need?", labels,
            lambda i: self.run_action(self.game.use_station, services[i]))

    # ---------------- Information buttons ----------------

    # List every mission with a tick for the finished ones
    def on_missions(self):
        self.log([f"[{'x' if m.done else ' '}] {m.name}: {m.description} ({m.reward} credits)"
                  for m in self.game.missions])

    # Summarise exploration progress
    def on_progress(self):
        p = self.game.progress()
        self.log([f"Planets visited: {p['planets_visited']}/{p['planets_total']}",
                  f"Missions done: {p['missions_done']}/{p['missions_total']}",
                  f"Turns played: {p['turns']}"])

    # ---------------- Game over ----------------

    # End the game with a pop-up if the player has won or lost
    def check_game_over(self):
        result = self.game.check_game_over()
        if result is None:
            return

        # Grey out every action so the finished game cannot continue
        for button in self.buttons.values():
            button.config(state="disabled")

        if result == "win":
            self.log(["Every mission is complete. You win!"])
            messagebox.showinfo("You win!", "Every mission is complete. Well done, captain!")
        else:
            self.log(["Your journey ends here. Game over."])
            messagebox.showinfo("Game over", "Your ship can't go on. Better luck next time!")
        self.on_progress()


# Open the window for a new game and run until it is closed
def run_gui(seed=None):
    root = tk.Tk()
    GameWindow(root, Game(seed=seed))
    root.mainloop()


# Run only when started directly: python3 gui.py
if __name__ == "__main__":
    run_gui()
