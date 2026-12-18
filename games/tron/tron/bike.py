import os
from tron.trail import TrailSegment


class Bike:
    """An Agent representing a player's light bike. The Bike always has a direction,
    and keeps moving in that direction every turn. Pressing a direction key changes
    the Bike's direction. The Bike leaves a TrailSegment behind it as it moves, and
    the game ends when a Bike collides with a wall or any trail segment.

    Attributes:
        name: "Bike <player_number>"
        position: The Bike's current position.
        character: ``'v'``, ``'^'``, ``'<'``, or ``'>'`` depending on direction.
        next_segment: Initially ``None``, this is a reference to the first TrailSegment.
        growing: When set to True, the trail will grow a new segment on its next move.
    """
    RIGHT = (1, 0)
    UP = (0, -1)
    LEFT = (-1, 0)
    DOWN = (0, 1)
    next_segment = None
    growing = False
    turn_counter = 0
    GROW_INTERVAL = 5  # The trail grows 1 segment longer every 5 turns.

    def __init__(self, player_number, start_position, start_direction):
        self.player_number = player_number
        self.position = start_position
        self.direction = start_direction
        self.name = f"Bike {player_number}"
        if self.player_number == 1:
            self.color = "blue"
        else:
            self.color = "red"

        if start_direction == self.RIGHT: self.character = '>'
        elif start_direction == self.LEFT: self.character = '<'
        elif start_direction == self.UP: self.character = '^'
        elif start_direction == self.DOWN: self.character = 'v'

    def play_turn(self, game):
        """On each turn, the bike uses its position and direction to figure out
        its next position. If the bike can move there (it's on the board and not
        occupied by a trail), it moves and leaves a trail segment behind. Otherwise,
        the game ends.
        """
        self.turn_counter += 1
        if self.turn_counter >= self.GROW_INTERVAL:
            self.growing = True
            self.turn_counter = 0

        x, y = self.position
        dx, dy = self.direction
        if self.can_move((x+dx, y+dy), game):
            self.position = (x+dx, y+dy)
            if self.next_segment:
                self.next_segment.move((x, y), game, growing=self.growing)
            elif self.growing:
                self.next_segment = TrailSegment(1, (x, y), self.player_number)
                game.add_agent(self.next_segment)
            self.growing = False
        else:
            game.log(f"Bike {self.player_number} crashed!")
            game.end()

    def handle_keystroke(self, keystroke, game):
        """Checks for direction keys and updates the Bike's direction and character.

        Each player's keys come from the console's RETRO_KEY_P<n>_<DIR>
        environment variables (player 1: WASD joystick, player 2: numeric keypad).
        """
        prefix = f"RETRO_KEY_P{self.player_number}_"
        defaults = {1: dict(UP="w", DOWN="s", LEFT="a", RIGHT="d"),
                    2: dict(UP="8", DOWN="2", LEFT="4", RIGHT="6")}[self.player_number]
        key = keystroke.name or str(keystroke)
        keys = {name: os.environ.get(prefix + name, default)
                for name, default in defaults.items()}

        if key == keys["RIGHT"] and self.direction != self.LEFT:
            self.direction = self.RIGHT
            self.character = '>'
        elif key == keys["UP"] and self.direction != self.DOWN:
            self.direction = self.UP
            self.character = '^'
        elif key == keys["LEFT"] and self.direction != self.RIGHT:
            self.direction = self.LEFT
            self.character = '<'
        elif key == keys["DOWN"] and self.direction != self.UP:
            self.direction = self.DOWN
            self.character = 'v'

    def can_move(self, position, game):
        on_board = game.on_board(position)
        empty = game.is_empty(position)
        return on_board and empty
