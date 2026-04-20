"""Direction enum for representing movement directions in the snake game."""

from enum import Enum


class Direction(Enum):
    """Enumeration of possible movement directions.
    
    Attributes:
        UP: Move upward (negative y direction)
        DOWN: Move downward (positive y direction)
        LEFT: Move left (negative x direction)
        RIGHT: Move right (positive x direction)
    """
    
    UP = "UP"
    DOWN = "DOWN"
    LEFT = "LEFT"
    RIGHT = "RIGHT"
    
    def opposite(self) -> 'Direction':
        """Get the opposite direction.
        
        Returns:
            The opposite Direction (UP↔DOWN, LEFT↔RIGHT)
        """
        opposites = {
            Direction.UP: Direction.DOWN,
            Direction.DOWN: Direction.UP,
            Direction.LEFT: Direction.RIGHT,
            Direction.RIGHT: Direction.LEFT
        }
        return opposites[self]
    
    def to_vector(self) -> tuple[int, int]:
        """Get the movement vector (dx, dy) for this direction.
        
        Returns:
            A tuple (dx, dy) representing the change in x and y coordinates
            when moving in this direction
        """
        vectors = {
            Direction.UP: (0, -1),
            Direction.DOWN: (0, 1),
            Direction.LEFT: (-1, 0),
            Direction.RIGHT: (1, 0)
        }
        return vectors[self]
