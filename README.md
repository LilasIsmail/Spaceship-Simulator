# Spaceship-Simulator

This project is a space exploration game in Python. The player picks a spaceship, travels between planets, collects resources, survives random events and completes missions, while managing fuel, supplies and ship condition.

Built for the BAU NEST Project Program.

## Features

- **Five planets**, each with its own resources, travel cost and hazard (heat, storms or hostile wildlife).
- **Resource management**: every action costs fuel or energy, and hazards damage the hull.
- **Random events** on trips, such as meteor showers, solar flares, fuel leaks, derelict ships and friendly traders.
- **Four missions** with credit rewards.
- **A home station** where you can buy fuel and repairs with your credits.
- **Two ways to play**: a text version in the terminal and a window version with buttons.

## Requirements

- **Python 3.10 or newer.** Check with `python3 --version`.
- Nothing else to install: the game only uses Python's standard library (Tkinter for the window, `random` for events).

## How to run

Download the project, open a terminal in the project folder and run one of these:

| Version | Command |
|---|---|
| Window (buttons) | `python3 interface/gui.py` |
| Window, with a fixed random seed | `python3 interface/gui.py --seed 42` |
| Text (terminal) | `python3 main.py` |
| Text, with a fixed random seed | `python3 main.py --seed 42` |

A fixed seed makes the random events happen the same way every time, which is useful for testing and for the live demo.

On Windows, use `python` instead of `python3`.

## How to play

You start at **Sea haven**, the home station, with full fuel, energy and hull and 50 credits.

Each turn you choose one action:

| Action | What it does |
|---|---|
| **Travel** | Fly to another planet. Costs fuel; the planet's hazard and a random event may follow. |
| **Explore** | Scan the current planet for resources. Costs energy. |
| **Mine** | Collect a resource into your cargo hold. Costs energy. |
| **Station** | At Sea haven only: buy fuel (also recharges energy) or repair the hull. |
| **Missions** | See every mission and which ones are done. |
| **Progress** | See planets visited, missions done and turns played. |

### How to win

Complete all four missions. Each one completes automatically as soon as its goal is met.

| Mission | Goal | Reward |
|---|---|---|
| Water Delivery | Bring 10 water to Ignis (water is mined on Glacia) | 100 credits |
| Explore the Universe | Visit all five planets | 200 credits |
| Crystal Collector | Carry 5 rare crystals (mined on Crystia) | 150 credits |
| Space Survivor | Survive 3 random events | 120 credits |

### How to lose

- Your **hull** reaches 0, or
- you run out of **fuel** and cannot reach any planet (and cannot buy fuel where you are).

**Tip:** Sea haven costs only 5 fuel to reach from anywhere, so fly home often to refuel and repair.

## Project structure

```
Spaceship-Simulator/
├── main.py           Starts the text version (ConsoleApp)
├── core/             The game logic
│   ├── game.py       The Game class: turn logic, actions, win and lose checks
│   ├── ship.py       The Spaceship class and the five ship types
│   ├── planet.py     The Planet class: mining and hazards
│   ├── mission.py    The Mission class: goals, completion and rewards
│   └── events.py     Random events during trips
├── config/
│   └── data.py       Shared game data: planets, missions, resources and hazards
├── interface/        What the player sees
│   ├── ui.py         Text screens: status, menus and safe number input
│   └── gui.py        The window version (Tkinter)
├── tests/            Unit tests for every file
├── demos/
│   └── demo_ui.py    Try the text screens on their own: python3 demos/demo_ui.py
├── .gitignore
└── README.md
```

The folders are arranged in layers: the front ends (`main.py` and the `interface/` folder) talk to the player and call `core/game.py`. The game calls the other logic files in `core/`, which read their data from `config/data.py`. Only the front ends print or read input; every other file returns values and messages.

## Running the tests

From the project folder:

```
python3 -m unittest discover tests
```

## Team

| Member | Role | Files |
|---|---|---|
| Lilas Ismail | World and missions | `core/planet.py`, `core/mission.py`, `config/data.py` and their tests |
| Sara Hilal | Ship, game flow and events | `core/ship.py`, `core/game.py`, `core/events.py`, `main.py` and their tests |
| Gadag Albotti | User interface | `interface/gui.py`, `interface/ui.py`, `demos/demo_ui.py`, `README.md` |

Mentor: Rumeysa
