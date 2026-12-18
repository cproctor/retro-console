import os
from random import randint, random
from retro.game import Game

# --- Configuration Constants ---
BOARD_WIDTH = 40
BOARD_HEIGHT = 16
PIPE_WIDTH = 4
GAP_SIZE = 6
SPAWN_RATE = 15  # Spawns a new pipe pair every 15 frames

class Flappy:
    name = "Flappy"

    def __init__(self, x=10, y=12):
        self.character = '%'
        self.position = (x, y)
        self.velocity = 1  # Natural falling state (gravity)
        self.color = "yellow"

    def handle_keystroke(self, keystroke, game):
        flap_keys = (
            os.environ.get("RETRO_KEY_P1_UP", "w"),
            os.environ.get("RETRO_KEY_P1_A", " "),
        )
        key = keystroke.name or str(keystroke)
        if key in flap_keys:
            self.velocity = -2  # Flap up

    def play_turn(self, game):
        x, y = self.position

        # Apply gravity/velocity
        new_y = y + self.velocity
        self.velocity = 1

        # 1. Boundary check
        if new_y < 0 or new_y >= BOARD_HEIGHT:
            game.log("Bird crashed into the boundaries!")
            game.end()
            return

        self.position = (x, new_y)

        # 2. Collision Check against individual pipe segments
        bird_x, bird_y = self.position
        for agent in game.agents:
            if getattr(agent, 'name', "").startswith("PipeSegment"):
                if agent.position == (bird_x, bird_y):
                    game.log(f"Collision detected with a pipe at {self.position}!")
                    game.end()
                    return


class PipeSpawner:
    name = "Spawner"
    display = False

    def play_turn(self, game):
        if game.turn_number > 0 and game.turn_number % SPAWN_RATE == 0:
            self.spawn_pipe_pair(game)

        game.state['score'] += 1

    def spawn_pipe_pair(self, game):
        min_height = 3
        available_height = BOARD_HEIGHT - GAP_SIZE

        top_height = randint(min_height, available_height - min_height)
        bottom_height = BOARD_HEIGHT - top_height - GAP_SIZE

        start_x = BOARD_WIDTH - PIPE_WIDTH

        # Spawn Top Pipe segments (from y=0 down to top_height)
        for y in range(0, top_height):
            for x_offset in range(PIPE_WIDTH):
                char = "█" if y < top_height - 1 else "═"
                segment = PipeSegment(start_x + x_offset, y, char)
                game.add_agent(segment)

        # Spawn Bottom Pipe segments (from the bottom up)
        for y in range(BOARD_HEIGHT - bottom_height, BOARD_HEIGHT):
            for x_offset in range(PIPE_WIDTH):
                char = "█" if y > BOARD_HEIGHT - bottom_height else "═"
                segment = PipeSegment(start_x + x_offset, y, char)
                game.add_agent(segment)


class PipeSegment:
    def __init__(self, x, y, char="█"):
        self.name = f"PipeSegment_{x}_{y}_{random()}"
        self.character = char
        self.position = (x, y)
        self.size = (1, 1)
        self.color = "green"

    def play_turn(self, game):
        x, y = self.position
        new_x = x - 1

        if new_x < 0:
            game.remove_agent(self)
        else:
            self.position = (new_x, y)


def main():
    flappy = Flappy(x=10, y=8)
    spawner = PipeSpawner()

    game = Game(
        agents=[flappy, spawner],
        state={'score': 0},
        board_size=(BOARD_WIDTH, BOARD_HEIGHT),
        framerate=11,
        dump_state="result.json",
        log_file="game.log",
    )

    game.play()


if __name__ == '__main__':
    main()
