"""Unit tests for the Game class (no window or menus needed).

The tests use names from the game itself, not fixed data values, so rebalancing
data.py does not break them.

Run all tests from the project folder: python -m unittest discover tests
"""

import unittest

from core.game import Game, clean_ship_name, DEFAULT_SHIP_NAME, MAX_SHIP_NAME_LENGTH
from core.ship import SHIP_TYPES


class TestGame(unittest.TestCase):
    """Game actions, missions and win/lose checks."""

    def setUp(self):
        """A fresh seeded game, its home planet and the first other planet, before each test."""
        self.game = Game(seed=42)
        self.home = self.game.home
        self.other = self.game.planets[1]

    def test_start(self):
        """The game starts docked at home with starting credits."""
        status = self.game.status()
        self.assertEqual(status["location"], self.home.name)
        self.assertEqual(status["turn"], 0)
        self.assertGreater(status["credits"], 0)
        self.assertTrue(self.game.at_station())

    def test_travel(self):
        """Travel moves the ship, counts a turn and spends fuel (name lookup ignores case)."""
        messages = self.game.travel(self.other.name.upper())
        self.assertIs(self.game.ship.location, self.other)
        self.assertEqual(self.game.turn, 1)
        self.assertEqual(self.game.ship.fuel, self.game.ship.max_fuel - self.other.travel_cost)
        self.assertTrue(messages[0].startswith(f"You arrive at {self.other.name}"))

    def test_travel_refused(self):
        """Bad travel requests return a message and change nothing."""
        self.assertIn("no planet", self.game.travel("Pluto")[0])
        self.assertIn("already on", self.game.travel(self.home.name)[0])
        self.game.ship.lose_fuel(self.game.ship.fuel)
        self.assertIn("Not enough fuel", self.game.travel(self.other.name)[0])
        self.assertEqual(self.game.turn, 0)

    def test_mine(self):
        """Mining moves a resource into the cargo; a refused mine changes nothing."""
        self.game.travel(self.other.name)
        resource, stock = next(iter(self.other.available_resources().items()))
        self.game.mine(resource, 1)
        self.assertTrue(self.game.ship.has_cargo(resource, 1))
        self.assertIn("Could not mine", self.game.mine(resource, stock + 1)[0])

    def test_destinations(self):
        """The destinations list never includes the current planet."""
        names = [d["planet"].name for d in self.game.destinations()]
        self.assertNotIn(self.home.name, names)
        self.assertEqual(len(names), len(self.game.planets) - 1)

    def test_station(self):
        """Station services work only at home and are paid for in credits."""
        self.game.ship.damage(10)
        credits = self.game.ship.credits
        self.game.use_station("repair")
        self.assertEqual(self.game.ship.hull, self.game.ship.max_hull)
        self.assertLess(self.game.ship.credits, credits)
        self.game.travel(self.other.name)
        self.assertIn("no station", self.game.use_station("refuel")[0])

    def test_visit_mission(self):
        """Visiting every planet completes the "visit" mission."""
        for planet in self.game.planets[1:]:
            self.game.ship.refuel(self.game.ship.max_fuel)   # keep enough fuel for the tour
            self.game.travel(planet.name)
        visit = next(m for m in self.game.missions if m.mission_type == "visit")
        self.assertTrue(visit.done)

    def test_game_over(self):
        """A destroyed ship loses; finishing every mission wins."""
        self.assertIsNone(self.game.check_game_over())
        for mission in self.game.missions:
            mission.done = True
        self.assertEqual(self.game.check_game_over(), "win")
        self.game.ship.damage(self.game.ship.max_hull)
        self.assertEqual(self.game.check_game_over(), "lose")

    def test_no_missions_no_win(self):
        """A game with no missions is never won automatically."""
        self.game.missions = []
        self.assertIsNone(self.game.check_game_over())

    def test_lose_reasons(self):
        """Each way of losing gives its own reason; a healthy ship has none."""
        self.assertIsNone(self.game.lose_reason())
        # Out of fuel at home with no credits
        self.game.ship.lose_fuel(self.game.ship.fuel)
        self.game.ship.spend(self.game.ship.credits)
        self.assertIn("cannot afford", self.game.lose_reason())
        # Stranded away from home
        self.game.ship.refuel(self.other.travel_cost)
        self.game.travel(self.other.name)
        self.game.ship.lose_fuel(self.game.ship.fuel)
        self.assertIn(f"stranded on {self.other.name}", self.game.lose_reason())
        # Hull destroyed (checked first)
        self.game.ship.damage(self.game.ship.max_hull)
        self.assertEqual(self.game.lose_reason(), "Your hull was destroyed.")

    def test_can_refuel_at_home(self):
        """Out of fuel at home is not a loss while the credits can buy enough fuel to leave."""
        nearest = min(self.game.planets[1:], key=lambda p: p.travel_cost)
        self.game.ship.lose_fuel(self.game.ship.fuel)
        self.game.ship.spend(self.game.ship.credits - nearest.travel_cost)   # exactly enough for one trip
        self.assertIsNone(self.game.lose_reason())
        self.game.use_station("refuel")
        self.assertTrue(self.game.travel(nearest.name)[0].startswith("You arrive"))

    def test_stuck_at_home_with_too_few_credits(self):
        """Credits for some fuel, but not enough for any trip, mean the player is stuck: a loss."""
        nearest = min(self.game.planets[1:], key=lambda p: p.travel_cost)
        self.game.ship.lose_fuel(self.game.ship.fuel)
        self.game.ship.spend(self.game.ship.credits - (nearest.travel_cost - 1))   # one fuel short
        self.assertIn("cannot afford enough to leave", self.game.lose_reason())
        self.assertEqual(self.game.check_game_over(), "lose")

    def test_turns_count_carried_out_actions(self):
        """Travel, explore, mine and a useful station visit each use one turn."""
        self.game.travel(self.other.name)
        self.game.explore()
        resource = next(iter(self.other.available_resources()))
        self.game.mine(resource, 1)
        self.game.ship.lose_fuel(1)
        self.game.travel(self.home.name)
        self.game.use_station("refuel")
        self.assertEqual(self.game.turn, 5)
        self.assertEqual(self.game.progress()["turns"], 5)

    def test_refused_actions_use_no_turn(self):
        """Refused actions and information screens do not use a turn."""
        self.game.travel("Pluto")                       # no such planet
        self.game.use_station("refuel")                 # tank and energy already full
        self.game.use_station("repair")                 # hull already full
        self.game.mine("not_a_resource", 1)             # nothing to mine
        self.game.progress()
        self.game.status()
        self.game.ship.lose_energy(self.game.ship.energy)
        self.game.explore()                             # no energy
        self.assertEqual(self.game.turn, 0)

    def test_nothing_happens_after_destruction(self):
        """Once a hazard destroys the ship, no event, survived count or mission follows."""
        hazardous = next(p for p in self.game.planets if p.hazard_level > 0)
        for seed in range(500):
            game = Game(seed=seed)
            game.ship.damage(game.ship.max_hull - 1)   # 1 hull left
            messages = game.travel(hazardous.name)
            if game.ship.is_destroyed():
                self.assertEqual(len(messages), 2)        # arrival + hazard only
                self.assertEqual(game.events_survived, 0)
                return
        self.fail("No seed made the hazard strike")

    def test_station_messages(self):
        """Station messages say why nothing was bought."""
        self.assertEqual(self.game.use_station("refuel")[0], "Your fuel tank is already full.")
        self.assertEqual(self.game.use_station("repair")[0], "Your hull needs no repairs.")
        self.game.ship.lose_fuel(10)
        self.game.ship.damage(10)
        self.game.ship.spend(self.game.ship.credits)
        self.assertEqual(self.game.use_station("refuel")[0], "You cannot afford any fuel.")
        self.assertEqual(self.game.use_station("repair")[0], "You cannot afford any repairs.")

    def test_max_mine_amount(self):
        """The mining limit is the smaller of the planet's stock and the free cargo space."""
        self.game.travel(self.other.name)
        resource, stock = next(iter(self.other.available_resources().items()))
        self.assertEqual(self.game.max_mine_amount(resource),
                         min(stock, self.game.ship.cargo_space_left()))
        self.assertEqual(self.game.max_mine_amount("not_a_resource"), 0)
        self.game.ship.add_cargo("water", self.game.ship.cargo_space_left())   # fill the hold
        self.assertEqual(self.game.max_mine_amount(resource), 0)



class TestShipChoice(unittest.TestCase):
    """Choosing a ship type and naming the ship when a game starts."""

    def test_game_uses_chosen_type_and_name(self):
        """Every ship type can start a game, with its own stats and the given name."""
        for key, info in SHIP_TYPES.items():
            with self.subTest(ship=key):
                game = Game(ship_type=key, ship_name="Comet")
                status = game.status()
                self.assertEqual(status["name"], "Comet")
                self.assertEqual(status["ship_type"], info["name"])
                self.assertEqual(status["max_fuel"], info["stats"]["max_fuel"])
                self.assertIsNone(game.check_game_over())

    def test_default_ship(self):
        """Without a choice, the game starts with an Explorer named DEFAULT_SHIP_NAME."""
        status = Game().status()
        self.assertEqual(status["ship_type"], SHIP_TYPES["explorer"]["name"])
        self.assertEqual(status["name"], DEFAULT_SHIP_NAME)

    def test_unknown_ship_type_rejected(self):
        """A ship type that does not exist raises an error."""
        with self.assertRaises(ValueError):
            Game(ship_type="submarine")

    def test_ship_options(self):
        """ship_options() lists every type in menu order, with a key Game accepts."""
        options = Game.ship_options()
        self.assertEqual([o["key"] for o in options], list(SHIP_TYPES))
        for option in options:
            with self.subTest(ship=option["key"]):
                self.assertEqual(option["name"], SHIP_TYPES[option["key"]]["name"])
                self.assertTrue(option["description"])
                Game(ship_type=option["key"])   # every key starts a game

    def test_ship_options_are_copies(self):
        """Changing the returned options does not change the real ship types."""
        options = Game.ship_options()
        options[0]["stats"]["max_fuel"] = 1
        options[0]["name"] = "Changed"
        first = next(iter(SHIP_TYPES.values()))
        self.assertNotEqual(first["stats"]["max_fuel"], 1)
        self.assertNotEqual(first["name"], "Changed")


class TestShipName(unittest.TestCase):
    """clean_ship_name() always gives the game a usable name."""

    def test_spaces_are_tidied(self):
        """Spaces at the ends are removed and repeated spaces, tabs or line breaks become one space."""
        self.assertEqual(clean_ship_name("  Star   Runner \t"), "Star Runner")
        self.assertEqual(clean_ship_name("Star\nRunner"), "Star Runner")

    def test_blank_names_use_default(self):
        """An empty or blank name falls back to the default name."""
        for blank in ("", "   ", "\t\n"):
            self.assertEqual(clean_ship_name(blank), DEFAULT_SHIP_NAME)

    def test_long_names_are_shortened(self):
        """Names longer than the limit are cut, without a trailing space."""
        long_name = "A" * (MAX_SHIP_NAME_LENGTH + 10)
        self.assertEqual(clean_ship_name(long_name), "A" * MAX_SHIP_NAME_LENGTH)
        cut_at_space = "B" * (MAX_SHIP_NAME_LENGTH - 1) + " CDE"
        self.assertEqual(clean_ship_name(cut_at_space), "B" * (MAX_SHIP_NAME_LENGTH - 1))

    def test_normal_names_unchanged(self):
        """An ordinary name is kept exactly, including letters from any language."""
        for name in ("Nova", "Falcon 9", "Yıldız", "نجمة"):
            self.assertEqual(clean_ship_name(name), name)

    def test_non_text_rejected(self):
        """A name that is not text is a programming mistake and raises an error."""
        with self.assertRaises(TypeError):
            clean_ship_name(None)

    def test_game_cleans_the_name(self):
        """Game applies the same rules to the name it is given."""
        self.assertEqual(Game(ship_name="   ").status()["name"], DEFAULT_SHIP_NAME)
        self.assertEqual(Game(ship_name="  Comet  ").status()["name"], "Comet")


if __name__ == "__main__":
    unittest.main()