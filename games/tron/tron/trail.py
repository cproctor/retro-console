class TrailSegment:
    """A segment of a Bike's light trail.

    TrailSegment doesn't have ``play_turn`` or ``handle_keystroke`` methods because
    it never does anything on its own. It only moves when the Bike, or the previous
    segment, tells it to move.

    Arguments:
        segment_id (int): Keeps track of how far back this segment is from the head.
        position (int, int): The initial position.
        player_number (int): Which player's trail this segment belongs to.

    Attributes:
        character: '*'
        next_segment: Initially ``None``, this is a reference to the next TrailSegment
            when this segment is not the last one in the trail.
    """
    character = '*'
    next_segment = None

    def __init__(self, segment_id, position, player_number):
        self.segment_id = segment_id
        self.player_number = player_number
        self.name = f"P{player_number} Trail segment {segment_id}"
        self.position = position
        if self.player_number == 1:
            self.color = "bright_blue"
        else:
            self.color = "bright_red"

    def move(self, new_position, game, growing=False):
        """When the Bike moves, it sets off a chain reaction, moving all its
        trail segments.

        Arguments:
            new_position (int, int): The new position.
            game (Game): A reference to the current game.
            growing (bool): (Default False) When True, the trail needs to
                add a new segment.
        """
        old_position = self.position
        self.position = new_position
        if self.next_segment:
            self.next_segment.move(old_position, game, growing=growing)
        elif growing:
            self.next_segment = TrailSegment(self.segment_id + 1, old_position, self.player_number)
            game.add_agent(self.next_segment)
