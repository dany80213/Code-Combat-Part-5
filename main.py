from player import Player
from view import ConsoleView
from controller import GameController
from random import randint

if __name__ == "__main__":
    p1 = Player("Name1", 100, randint(1, 20), randint(1, 20))
    p2 = Player("Name2", 100, randint(1, 20), randint(1, 20))
    view = ConsoleView()
    controller = GameController(view, p1, p2)
    controller.start_game_loop()




