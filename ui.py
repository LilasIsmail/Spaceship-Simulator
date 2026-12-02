"""Text screens for the console version of the game.

Everything the player sees and types in the terminal goes through this module;
it is the only console module that calls print() and input(). Other modules
return values and messages, and the front end passes them here to show.
"""

LINE = "=" * 50


def show_title():
    """Show the game's title screen."""
    print(LINE)
    print("        SPACE EXPLORATION SIMULATOR")
    print(LINE)
    print("Explore planets, collect resources and complete missions.")
    print("Watch your fuel and hull: run out and your journey ends.")
    print()


def ask_number(prompt, low, high):
    """Ask until the player types a whole number from low to high, and return it.

    Bad input (letters, empty answers, decimals, numbers out of range) is
    rejected with a message instead of crashing the game.
    """
    if low > high:
        raise ValueError(f"No valid choice: low ({low}) is greater than high ({high})")

    while True:
        answer = input(f"{prompt} ({low}-{high}): ").strip()

        # int() is the real test: it rejects text that only looks like a number
        try:
            number = int(answer)
        except ValueError:
            print(f"Please type a number from {low} to {high}.")
            continue

        if low <= number <= high:
            return number

        print(f"Please type a number from {low} to {high}.")


def _bar(value, maximum, width=10):
    """Return a text bar such as [######----] showing value out of maximum."""
    if maximum <= 0:
        return "[" + "-" * width + "]"

    # Keep the filled part between 0 and width, even if value is out of range
    filled = round(width * value / maximum)
    filled = max(0, min(width, filled))
    return "[" + "#" * filled + "-" * (width - filled) + "]"


def show_status(ship, planet_name):
    """Show the ship's stats and where it is."""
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

    # List the cargo, or say it is empty
    if stats["cargo"]:
        items = ", ".join(f"{name} x{qty}" for name, qty in stats["cargo"].items())
    else:
        items = "empty"

    print(f"Cargo ({stats['cargo_used']}/{stats['cargo_capacity']}): {items}")
    print(LINE)


def show_menu(options):
    """Show a numbered menu and return the number picked (starting at 1).

    Returns None without asking if there are no options to choose from.
    """
    if not options:
        print("There is nothing to choose from.")
        return None

    print("What do you want to do?")

    for number, option in enumerate(options, start=1):
        print(f"  {number}. {option}")

    return ask_number("Choose", 1, len(options))


def choose_planet(planets, current_planet_name):
    """List the planets the ship can fly to and return the chosen one.

    Returns None if the player chooses to stay, or if there is nowhere to go.
    """
    # The ship cannot travel to the planet it is already on
    destinations = [p for p in planets if p.name != current_planet_name]

    if not destinations:
        print("There are no other planets to travel to.")
        return None

    print("Where do you want to go?")
    print("  0. Stay here")

    for number, planet in enumerate(destinations, start=1):
        print(f"  {number}. {planet.name:<10} fuel {planet.travel_cost:>3}  "
              f"- {planet.description}")

    choice = ask_number("Choose", 0, len(destinations))

    if choice == 0:
        return None

    return destinations[choice - 1]


def show_message(message):
    """Show a message from the game; empty messages and None are skipped."""
    if message:
        print(f">> {message}")


def pause():
    """Wait until the player presses Enter, so they can read what just happened."""
    input("Press Enter to continue...")


def show_ending(won, ship):
    """Show the final screen for a win or a loss."""
    print(LINE)

    if won:
        print("MISSION ACCOMPLISHED! Every mission is complete.")
    else:
        print("GAME OVER. Your journey has ended.")

    print(f"Final credits: {ship.credits}")
    print(LINE)
