# Everything the player sees and types goes through this file.
# It is the only file that calls print() and input().
# Other files return values and messages, and the game passes them here to show.


LINE = "=" * 50


# Shows the game's title screen.
def show_title():
    print(LINE)
    print("        SPACE EXPLORATION SIMULATOR")
    print(LINE)
    print("Explore planets, collect resources and complete missions.")
    print("Watch your fuel and hull: run out and your journey ends.")
    print()


# Keeps asking until the player types a whole number between low and high.
# This is the only way the game reads numbers, so bad input can never crash it.
def ask_number(prompt, low, high):

    while True:
        answer = input(f"{prompt} ({low}-{high}): ").strip()

        # Reject anything that is not a whole number, such as "abc" or "".
        if not answer.isdigit():
            print(f"Please type a number from {low} to {high}.")
            continue

        number = int(answer)

        # Reject numbers outside the allowed range.
        if number < low or number > high:
            print(f"Please type a number from {low} to {high}.")
            continue

        return number


# Builds a text bar such as [######----] for a stat.
def _bar(value, maximum, width=10):

    if maximum <= 0:
        return "[" + "-" * width + "]"

    filled = round(width * value / maximum)
    return "[" + "#" * filled + "-" * (width - filled) + "]"


# Shows the ship's stats and where it is.
def show_status(ship, planet_name):

    stats = ship.status()

    print(LINE)
    print(f"Ship: {stats['name']}    Location: {planet_name}")
    print(f"Fuel   {_bar(stats['fuel'], stats['max_fuel'])} "
          f"{stats['fuel']}/{stats['max_fuel']}")
    print(f"Energy {_bar(stats['energy'], stats['max_energy'])} "
          f"{stats['energy']}/{stats['max_energy']}")
    print(f"Hull   {_bar(stats['hull'], stats['max_hull'])} "
          f"{stats['hull']}/{stats['max_hull']}")
    print(f"Credits: {stats['credits']}")

    # List the cargo, or say it is empty.
    if stats["cargo"]:
        items = ", ".join(f"{name} x{qty}" for name, qty in stats["cargo"].items())
    else:
        items = "empty"

    print(f"Cargo ({stats['cargo_used']}/{stats['cargo_capacity']}): {items}")
    print(LINE)


# Shows a numbered menu and returns the number the player picks (starting at 1).
def show_menu(options):

    print("What do you want to do?")

    for number, option in enumerate(options, start=1):
        print(f"  {number}. {option}")

    return ask_number("Choose", 1, len(options))


# Lists the planets the ship can fly to, with their fuel cost.
# Returns the chosen planet, or None if the player cancels.
def choose_planet(planets, current_planet_name):

    # The ship cannot travel to the planet it is already on.
    destinations = [p for p in planets if p.name != current_planet_name]

    print("Where do you want to go?")
    print("  0. Stay here")

    for number, planet in enumerate(destinations, start=1):
        print(f"  {number}. {planet.name:<10} fuel {planet.travel_cost:>3}  "
              f"- {planet.description}")

    choice = ask_number("Choose", 0, len(destinations))

    if choice == 0:
        return None

    return destinations[choice - 1]


# Shows a message from the game, skipping empty ones (None means nothing happened).
def show_message(message):

    if message:
        print(f">> {message}")


# Waits until the player presses Enter, so they can read what just happened.
def pause():
    input("Press Enter to continue...")


# Shows the final screen when the game ends.
def show_ending(won, ship):

    print(LINE)

    if won:
        print("MISSION ACCOMPLISHED! Every mission is complete.")
    else:
        print("GAME OVER. Your journey has ended.")

    print(f"Final credits: {ship.credits}")
    print(LINE)


# Lets you try the screens on their own with: python ui.py
if __name__ == "__main__":

    from ship import Spaceship

    # A stand-in planet, so this demo works without planet.py.
    class FakePlanet:
        def __init__(self, name, travel_cost, description):
            self.name = name
            self.travel_cost = travel_cost
            self.description = description

    planets = [
        FakePlanet("Sea haven", 5, "A safe home station."),
        FakePlanet("Ignis", 15, "A volcanic planet."),
        FakePlanet("Glacia", 15, "An icy moon."),
    ]

    # Start at Sea haven, fly to Ignis, and pick up some water.
    ship = Spaceship("Nova")
    ship.dock(planets[0])
    ship.travel(planets[1])
    ship.add_cargo("water", 5)

    show_title()
    show_status(ship, ship.location.name)
    choice = show_menu(["Travel", "Explore", "Mine", "Quit"])
    show_message(f"You picked option {choice}.")
    planet = choose_planet(planets, ship.location.name)
    show_message(f"Destination: {planet.name}" if planet else "You stayed put.")
    show_ending(True, ship)
