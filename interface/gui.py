"""The game's window version, built with Tkinter (part of Python, nothing to install).
Like the console version, this file only shows things and reacts to clicks.
All game rules live in Game (game.py): each button calls one Game method,
and the Game returns a list of messages for the window to show.

When it opens, a start screen lets the player name their ship and choose one of
the ship types; the Restart button brings that screen back for a new game.

Run from the project folder:
     python3 interface/gui.py            (normal game)
     python3 interface/gui.py --seed 42  (repeatable hazards and events, for the demo)

Game methods used here:
  Game.ship_options()         the ship types for the start screen
  game.status()               ship stats plus turn and location
  game.destinations()         planets to fly to, with cost and affordable
  game.travel(planet_name)    list of messages
  game.explore()              list of messages
  game.mine(resource, amount) list of messages
  game.at_station()           True at the home station
  game.use_station(service)   "refuel" or "repair"; list of messages
  game.missions, game.progress()
  game.check_game_over()      "win", "lose" or None
"""

import sys
from pathlib import Path

# Started directly (python3 interface/gui.py or VS Code's Run button): Python then only
# looks inside this file's folder, so add the project folder to find core/ and config/
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import argparse
import random
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from core.game import (Game, DEFAULT_SHIP_NAME, MAX_SHIP_NAME_LENGTH,
                       EXPLORE_ENERGY_COST, FUEL_PRICE, REPAIR_PRICE)

# ---------------- Colours ----------------

SPACE = "#0b1026"        # background of the map and the log
STAR = "#cfd8ff"
TEXT = "#e8ecff"

# Main colour and a lighter shine for each planet; unknown planets get grey
PLANET_COLORS = {
    "Sea haven": ("#2a9d8f", "#7fd6cb"),
    "Ignis": ("#e63946", "#ff9f80"),
    "Glacia": ("#8ecae6", "#f1faff"),
    "Verdana": ("#52b04f", "#a7e59a"),
    "Crystia": ("#9b5de5", "#d7b8ff"),
}
DEFAULT_PLANET_COLOR = ("#8d99ae", "#d9dee7")

# Colour of each stat bar
BAR_COLORS = {"fuel": "#f4a261", "energy": "#ffd166", "hull": "#06d6a0"}

# Words that colour a log message green (good news) or red (bad news)
GOOD_WORDS = ("mission completed", "you win", "pays you", "bought", "repaired",
              "you mine", "find:", "salvage")
BAD_WORDS = ("damage", "lose", "lost", "leak", "not enough", "game over",
             "hazard", "could not", "no station", "nothing")


def setup_style(root):
    """Use the "clam" theme, which allows coloured bars, and make one bar style per stat."""
    style = ttk.Style(root)
    style.theme_use("clam")

    # Match the window background to the panels, and indent the panel titles
    root.configure(bg=style.lookup("TFrame", "background"))
    style.configure("TLabelframe", labelmargins=(10, 2, 10, 2))
    style.configure("TLabelframe.Label", font=("Helvetica", 12, "bold"))
    for stat, color in BAR_COLORS.items():
        style.configure(f"{stat}.Horizontal.TProgressbar",
                        background=color, troughcolor="#2b2f45",
                        bordercolor="#2b2f45", lightcolor=color, darkcolor=color)


def rules_text(game):
    """Return the how-to-play text, using the real missions, home planet and prices from the game."""
    lines = [
        "GOAL",
        "Complete every mission to win the game.",
        "",
        "THE MISSIONS",
    ]
    for mission in game.missions:
        lines.append(f"  \u2022 {mission.description}  (reward: {mission.reward} credits)")
    lines += [
        "",
        "HOW YOU LOSE",
        "  \u2022 Your hull reaches 0: the ship is destroyed.",
        "  \u2022 You are stranded: not enough fuel to fly anywhere,",
        "    and you cannot buy enough at the station.",
        "",
        "THE BUTTONS",
        "  Travel    Fly to another planet (or click a planet on the map). Costs fuel.",
        f"  Explore   Scan the planet you are on. Costs {EXPLORE_ENERGY_COST} energy.",
        "  Mine      Collect a resource here into your cargo. Costs energy.",
        f"  Station   At {game.home.name} only: buy fuel ({FUEL_PRICE} credit each)",
        f"            or repair the hull ({REPAIR_PRICE} credits per point).",
        "  Missions  See your missions and which are done.",
        "  Progress  See how many planets you have visited.",
        "  Restart   Start a new voyage with a new ship.",
        "",
        "TIPS",
        f"  \u2022 Keep enough fuel to get back to {game.home.name}.",
        "  \u2022 Hazards and random events can damage your hull, so repair often.",
        "  \u2022 Mission rewards give you credits to spend at the station.",
    ]
    return "\n".join(lines)


def show_rules(root, game):
    """Open a small window that explains how to play, win and lose."""
    top = tk.Toplevel(root)
    top.title("How to play")
    top.configure(bg=SPACE)
    top.transient(root)

    text = tk.Text(top, width=72, height=30, wrap="word", bg=SPACE, fg=TEXT,
                   font=("Menlo", 12), padx=16, pady=12, relief="flat", highlightthickness=0)
    text.insert("1.0", rules_text(game))

    # Colour the section headings gold so the window is easy to scan
    text.tag_config("heading", foreground="#ffd166", font=("Menlo", 13, "bold"))
    for heading in ("GOAL", "THE MISSIONS", "HOW YOU LOSE", "THE BUTTONS", "TIPS"):
        start = text.search(heading, "1.0", "end")
        if start:
            text.tag_add("heading", start, f"{start} lineend")

    text.config(state="disabled")      # read-only
    text.pack(fill="both", expand=True)
    ttk.Button(top, text="Got it", command=top.destroy).pack(pady=(0, 12))
    top.bind("<Escape>", lambda event: top.destroy())
    return top


class ShipSetup:
    """The start screen: name the ship and choose a ship type, then launch."""

    def __init__(self, root, on_launch, on_cancel, cancel_text="Quit"):
        """Open the start screen; on_launch(ship_type, ship_name) runs when the player launches."""
        self.on_launch = on_launch
        self.on_cancel = on_cancel

        self.top = tk.Toplevel(root)
        self.top.title("New voyage")
        self.top.configure(bg=ttk.Style(root).lookup("TFrame", "background"))
        self.top.resizable(False, False)
        if root.winfo_viewable():         # during a restart, keep it on top of the game
            self.top.transient(root)
        self.top.protocol("WM_DELETE_WINDOW", self.cancel)   # the red close button = cancel

        body = ttk.Frame(self.top, padding=20)
        body.pack(fill="both", expand=True)

        self._build_name(body)
        self._build_ship_choice(body)

        # Launch and cancel buttons; Enter launches and Escape cancels
        buttons = ttk.Frame(body)
        buttons.pack(fill="x", pady=(16, 0))
        ttk.Button(buttons, text="Launch", command=self.launch).pack(side="right")
        ttk.Button(buttons, text=cancel_text, command=self.cancel).pack(side="right", padx=8)
        ttk.Button(buttons, text="How to play",
                   command=lambda: show_rules(self.top, Game())).pack(side="left")
        self.top.bind("<Return>", lambda event: self.launch())
        self.top.bind("<Escape>", lambda event: self.cancel())

        self.top.grab_set()               # block the game window until a choice is made
        self.name_entry.focus_set()

    def _build_name(self, parent):
        """Create the ship name box, filled in with the default name."""
        ttk.Label(parent, text="Name your ship", font=("Helvetica", 14, "bold")).pack(anchor="w")

        self.name_var = tk.StringVar(value=DEFAULT_SHIP_NAME)

        # Refuse typing beyond the game's maximum name length
        fits = parent.register(lambda text: len(text) <= MAX_SHIP_NAME_LENGTH)
        self.name_entry = ttk.Entry(parent, textvariable=self.name_var, width=32,
                                    validate="key", validatecommand=(fits, "%P"))
        self.name_entry.pack(anchor="w", pady=(4, 2))
        self.name_entry.select_range(0, "end")   # typing replaces the default name

        ttk.Label(parent, foreground="#666",
                  text=f"Up to {MAX_SHIP_NAME_LENGTH} characters. "
                       f"Leave it blank to fly as {DEFAULT_SHIP_NAME}.").pack(anchor="w")

    def _build_ship_choice(self, parent):
        """Create one row per ship type: a coloured rocket, its name, description and stats."""
        ttk.Label(parent, text="Choose your ship",
                  font=("Helvetica", 14, "bold")).pack(anchor="w", pady=(16, 4))

        options = Game.ship_options()
        self.type_var = tk.StringVar(value=options[0]["key"])

        for option in options:
            row = ttk.Frame(parent, padding=(0, 6))
            row.pack(fill="x")

            # A small rocket in the ship's own colour
            icon = tk.Canvas(row, width=36, height=40, bg=SPACE, highlightthickness=0)
            icon.create_polygon(18, 6, 9, 26, 27, 26, fill=option["color"], outline="")
            icon.create_polygon(13, 26, 23, 26, 18, 34, fill="#f4a261", outline="")
            icon.grid(row=0, column=0, rowspan=3, padx=(0, 10), sticky="n")

            ttk.Radiobutton(row, text=f"{option['name']}  ·  {option['model']}",
                            variable=self.type_var, value=option["key"]).grid(
                row=0, column=1, sticky="w")

            details = ttk.Label(row, text=option["description"], wraplength=420, foreground="#444")
            details.grid(row=1, column=1, sticky="w")

            stats = option["stats"]
            numbers = ttk.Label(row, foreground="#666",
                                text=f"Fuel {stats['max_fuel']}  ·  Energy {stats['max_energy']}  ·  "
                                     f"Hull {stats['max_hull']}  ·  Cargo {stats['cargo_capacity']}")
            numbers.grid(row=2, column=1, sticky="w")

            # Clicking anywhere on the row picks that ship, not only the round button
            for widget in (row, icon, details, numbers):
                widget.bind("<Button-1>", lambda event, key=option["key"]: self.type_var.set(key))

    def launch(self):
        """Close the start screen and start a game with the chosen name and ship."""
        ship_type, ship_name = self.type_var.get(), self.name_var.get()
        self.top.destroy()
        self.on_launch(ship_type, ship_name)

    def cancel(self):
        """Close the start screen without starting a game."""
        self.top.destroy()
        self.on_cancel()


class GameWindow:
    """The main window: status at the top, buttons in the middle, message log at the bottom."""

    def __init__(self, root, game, seed=None):
        """Build the three parts of the window and show the starting state."""
        self.root = root
        self.game = game
        self.seed = seed              # reused when the player restarts

        root.title("Space Exploration Simulator")
        root.minsize(640, 640)

        setup_style(root)
        self._build_map()
        self._build_status()
        self._build_buttons()
        self._build_log()

        self.start_new_game(game)

    # ---------------- Starting and restarting ----------------

    def start_new_game(self, game):
        """Switch the window to a new game: clear the log, turn the buttons back on and redraw."""
        self.game = game

        self.log_box.config(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.config(state="disabled")

        for button in self.buttons.values():
            button.config(state="normal")

        self.refresh()
        s = game.status()
        self.log([f"Welcome aboard the {s['name']}, your {s['ship_type']} ({s['model']})! "
                  "Complete every mission without losing your ship.",
                  "Tip: click a planet on the map to fly there."])

    def on_restart(self):
        """Ask before throwing away a game in progress, then show the start screen again."""
        if self.game.check_game_over() is None:
            if not messagebox.askyesno("Restart",
                                       "Start a new voyage? Your current progress will be lost."):
                return

        # Cancelling the start screen during a restart just goes back to the current game
        ShipSetup(self.root,
                  on_launch=lambda ship_type, ship_name: self.start_new_game(
                      Game(ship_type=ship_type, ship_name=ship_name, seed=self.seed)),
                  on_cancel=lambda: None,
                  cancel_text="Keep playing")

    # ---------------- Part 0: the space map ----------------

    def _build_map(self):
        """Draw the stars and one planet per game planet; planets can be clicked to travel."""
        self.map = tk.Canvas(self.root, height=190, bg=SPACE, highlightthickness=0)
        self.map.pack(fill="x", padx=10, pady=(10, 0))
        self.map.bind("<Configure>", lambda event: self.draw_map())

    def draw_map(self):
        """Redraw the whole map (called when the window is resized and after every action)."""
        canvas = self.map
        canvas.delete("all")
        width = max(canvas.winfo_width(), 600)
        height = 190

        # Stars: a fixed seed puts them in the same places every time
        stars = random.Random(7)
        for _ in range(90):
            x, y, size = stars.randint(0, width), stars.randint(0, height), stars.choice([1, 1, 2])
            canvas.create_oval(x, y, x + size, y + size, fill=STAR, outline="")

        # Planets spread evenly across the map, bobbing up and down a little
        planets = self.game.planets
        gap = width / (len(planets) + 1)
        current = self.game.ship.location
        visited = self.game.ship.planets_visited
        ship_color = self.game.status()["color"]   # the rocket uses the chosen ship's colour

        for i, planet in enumerate(planets):
            x = gap * (i + 1)
            y = 85 if i % 2 == 0 else 105
            r = 26
            color, shine = PLANET_COLORS.get(planet.name, DEFAULT_PLANET_COLOR)
            tag = f"planet{i}"

            # A glowing ring around the planet the ship is on
            if planet is current:
                canvas.create_oval(x - r - 9, y - r - 9, x + r + 9, y + r + 9,
                                   outline="#ffd166", width=3, dash=(4, 3), tags=tag)

            # The planet itself, with a small shine to make it look round
            canvas.create_oval(x - r, y - r, x + r, y + r, fill=color, outline="", tags=tag)
            canvas.create_oval(x - r * 0.6, y - r * 0.65, x - r * 0.05, y - r * 0.15,
                               fill=shine, outline="", tags=tag)

            # Name underneath; a tick for visited planets
            label = planet.name + ("  ✓" if planet.name in visited else "")
            canvas.create_text(x, y + r + 16, text=label, fill=TEXT,
                               font=("Helvetica", 11, "bold"), tags=tag)
            canvas.create_text(x, y + r + 31, text=f"{planet.travel_cost} fuel",
                               fill="#9aa3c7", font=("Helvetica", 9), tags=tag)

            # The ship: a small rocket above the current planet
            if planet is current:
                top = y - r - 42   # high enough to clear the gold ring
                canvas.create_polygon(x, top, x - 9, top + 18, x + 9, top + 18,
                                      fill=ship_color, outline="")
                canvas.create_polygon(x - 5, top + 18, x + 5, top + 18, x, top + 26,
                                      fill="#f4a261", outline="")

            # Clicking a planet flies there; the hand cursor shows it can be clicked
            canvas.tag_bind(tag, "<Button-1>", lambda event, p=planet: self.fly_to(p))
            canvas.tag_bind(tag, "<Enter>", lambda event: canvas.config(cursor="hand2"))
            canvas.tag_bind(tag, "<Leave>", lambda event: canvas.config(cursor=""))

    def fly_to(self, planet):
        """Fly to a planet clicked on the map (unless the game is over or the ship is there)."""
        if self.game.check_game_over() is not None:
            return
        if planet is self.game.ship.location:
            self.log([f"You are already on {planet.name}."])
            return
        self.run_action(self.game.travel, planet.name)

    # ---------------- Part 1: the status panel ----------------

    def _build_status(self):
        """Create the labels and bars that show the ship's stats."""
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

            bar = ttk.Progressbar(frame, length=300, mode="determinate",
                                  style=f"{stat}.Horizontal.TProgressbar")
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

    def refresh(self):
        """Read the game's status, update every label and bar, and redraw the map."""
        s = self.game.status()

        self.title_label.config(text=f"{s['name']} ({s['ship_type']})  ·  {s['location']}  ·  "
                                     f"Turn {s['turn']}")

        for stat in ["fuel", "energy", "hull"]:
            self.bars[stat].config(maximum=s["max_" + stat], value=s[stat])
            self.numbers[stat].config(text=f"{s[stat]}/{s['max_' + stat]}")

        self.credits_label.config(text=f"Credits: {s['credits']}")

        cargo = ", ".join(f"{qty} {item}" for item, qty in s["cargo"].items()) or "empty"
        self.cargo_label.config(text=f"Cargo ({s['cargo_used']}/{s['cargo_capacity']}): {cargo}")

        # Move the ship and update the ticks on the map
        self.draw_map()

    # ---------------- Part 2: the action buttons ----------------

    def _build_buttons(self):
        """Create one button per action."""
        frame = ttk.Frame(self.root, padding=(10, 5))
        frame.pack(fill="x")

        actions = [
            ("Travel", self.on_travel),
            ("Explore", lambda: self.run_action(self.game.explore)),
            ("Mine", self.on_mine),
            ("Station", self.on_station),
            ("Missions", self.on_missions),
            ("Progress", self.on_progress),
            ("Rules", lambda: show_rules(self.root, self.game)),
            ("Restart", self.on_restart),
        ]

        self.buttons = {}
        for column, (text, command) in enumerate(actions):
            button = ttk.Button(frame, text=text, command=command)
            button.grid(row=0, column=column, sticky="we", padx=3)
            frame.columnconfigure(column, weight=1)
            self.buttons[text] = button

    def run_action(self, action, *args):
        """Run one Game action, then show its messages, update the screen and check for the end."""
        self.log(action(*args))
        self.refresh()
        self.check_game_over()

    # ---------------- Part 3: the message log ----------------

    def _build_log(self):
        """Create the scrolling box where game messages appear."""
        frame = ttk.LabelFrame(self.root, text="Log", padding=5)
        frame.pack(fill="both", expand=True, padx=10, pady=(5, 10))

        self.log_box = tk.Text(frame, height=10, wrap="word", state="disabled",
                               bg=SPACE, fg=TEXT, insertbackground=TEXT,
                               font=("Menlo", 12), padx=8, pady=6, relief="flat")

        # Colours for good news, bad news and normal messages
        self.log_box.tag_config("good", foreground="#06d6a0")
        self.log_box.tag_config("bad", foreground="#ff6b6b")
        self.log_box.tag_config("normal", foreground=TEXT)
        scrollbar = ttk.Scrollbar(frame, command=self.log_box.yview)
        self.log_box.config(yscrollcommand=scrollbar.set)

        self.log_box.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def log(self, messages):
        """Add a list of messages to the bottom of the log."""
        # The box is read-only, so unlock it briefly to add the lines
        self.log_box.config(state="normal")
        for message in messages:
            self.log_box.insert("end", f"> {message}\n", self.message_color(message))
        self.log_box.insert("end", "\n")
        self.log_box.config(state="disabled")
        self.log_box.see("end")

    def message_color(self, message):
        """Pick a colour tag for a message from the words in it."""
        text = message.lower()
        if any(word in text for word in GOOD_WORDS):
            return "good"
        if any(word in text for word in BAD_WORDS):
            return "bad"
        return "normal"

    # ---------------- Pop-up list for choosing one option ----------------

    def choose_from_list(self, title, prompt, labels, on_choose):
        """Show a small window with a list; on_choose(index) runs when the player picks one."""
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

        def choose():
            """Close the picker and pass the chosen index on."""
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

    def on_travel(self):
        """Travel: pick a destination; trips the ship cannot afford are marked."""
        options = self.game.destinations()
        labels = []
        for option in options:
            note = "" if option["affordable"] else "   (not enough fuel)"
            labels.append(f"{option['planet'].name}  -  {option['cost']} fuel{note}")

        self.choose_from_list(
            "Travel", "Where do you want to go?", labels,
            lambda i: self.run_action(self.game.travel, options[i]["planet"].name))

    def on_mine(self):
        """Mine: pick a resource, then an amount that fits the stock and the cargo hold."""
        resources = list(self.game.ship.location.available_resources().items())
        if not resources:
            self.log(["There is nothing to mine here."])
            return

        labels = [f"{item}  ({stock} left)" for item, stock in resources]

        def ask_amount(index):
            """Second step: ask how much once a resource is chosen."""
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

    def on_station(self):
        """Station: refuel or repair; away from home, explain where the station is."""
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

    def on_missions(self):
        """List every mission with a tick for the finished ones."""
        self.log([f"[{'x' if m.done else ' '}] {m.name}: {m.description} ({m.reward} credits)"
                  for m in self.game.missions])

    def on_progress(self):
        """Summarise exploration progress."""
        p = self.game.progress()
        self.log([f"Planets visited: {p['planets_visited']}/{p['planets_total']}",
                  f"Missions done: {p['missions_done']}/{p['missions_total']}",
                  f"Turns played: {p['turns']}"])

    # ---------------- Game over ----------------

    def check_game_over(self):
        """End the game with a pop-up if the player has won or lost."""
        result = self.game.check_game_over()
        if result is None:
            return

        # Grey out every action so the finished game cannot continue; Rules and Restart stay on
        for text, button in self.buttons.items():
            if text not in ("Rules", "Restart"):
                button.config(state="disabled")

        if result == "win":
            self.log(["Every mission is complete. You win!"])
            messagebox.showinfo("You win!", "Every mission is complete. Well done, captain!")
        else:
            self.log(["Your journey ends here. Game over."])
            messagebox.showinfo("Game over", "Your ship can't go on. Better luck next time!")
        self.on_progress()
        self.log(["Press Restart to start a new voyage."])


def run_gui(seed=None):
    """Show the start screen, then open the game window and run until it is closed."""
    root = tk.Tk()
    root.title("Space Exploration Simulator")
    setup_style(root)
    root.withdraw()                   # hide the empty game window behind the start screen

    def launch(ship_type, ship_name):
        """Build the game window for the chosen ship and show it."""
        GameWindow(root, Game(ship_type=ship_type, ship_name=ship_name, seed=seed), seed=seed)
        root.deiconify()

    # Quitting the very first start screen closes the program
    ShipSetup(root, on_launch=launch, on_cancel=root.destroy, cancel_text="Quit")
    root.mainloop()


def main():
    """Read the optional seed and start the window version."""
    parser = argparse.ArgumentParser(description="Space exploration game (window version)")
    parser.add_argument("--seed", type=int, help="fixed random seed for a repeatable game")
    run_gui(parser.parse_args().seed)


# Run only when started directly: python3 interface/gui.py
if __name__ == "__main__":
    main()
