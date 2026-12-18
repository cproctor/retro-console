from retro.game import Game
from tron.bike import Bike

BOARD_WIDTH = 32
BOARD_HEIGHT = 16


class Scorekeeper:
    """Tracks how many turns the game has survived as the score."""
    name = "Scorekeeper"
    display = False

    def play_turn(self, game):
        game.state['score'] = game.turn_number


def main():
    p1 = Bike(player_number=1, start_position=(5, 8), start_direction=Bike.RIGHT)
    p2 = Bike(player_number=2, start_position=(25, 8), start_direction=Bike.LEFT)
    scorekeeper = Scorekeeper()

    game = Game(
        agents=[p1, p2, scorekeeper],
        state={'score': 0},
        board_size=(BOARD_WIDTH, BOARD_HEIGHT),
        framerate=8,
        dump_state="result.json",
        log_file="game.log",
    )
    game.play()


if __name__ == '__main__':
    main()
