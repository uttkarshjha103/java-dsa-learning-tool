"""Snake class for representing the snake entity in the game."""

from typing import List
from .position import Position
from .direction import Direction


class Snake:
    """Represents the snake entity with its segments and movement logic.
    
    The snake is represented as a list of Position objects where:
    - Index 0 is the head (front of snake)
    - Index n-1 is the tail (back of snake)
    - Each segment occupies exactly one grid cell
    
    Attributes:
        segments: List of Position objects representing snake body (head at index 0)
        direction: Current movement direction of the snake
    """
    
    def __init__(self, segments: List[Position], direction: Direction):
        """Initialize a Snake with segments and direction.
        
        Args:
            segments: List of Position objects (head at index 0)
            direction: Initial movement direction
        """
        if not segments:
            raise ValueError("Snake must have at least one segment")
        self.segments = segments
        self.direction = direction
    
    def get_head(self) -> Position:
        """Get the head position of the snake.
        
        Returns:
            Position object representing the snake's head (first segment)
        """
        return self.segments[0]
    
    def get_tail(self) -> Position:
        """Get the tail position of the snake.
        
        Returns:
            Position object representing the snake's tail (last segment)
        """
        return self.segments[-1]
    
    def get_length(self) -> int:
        """Get the current length of the snake.
        
        Returns:
            Integer representing the number of segments in the snake
        """
        return len(self.segments)
    
    def contains_position(self, pos: Position) -> bool:
        """Check if a position is occupied by any segment of the snake.
        
        Args:
            pos: Position object to check
            
        Returns:
            True if the position is occupied by any snake segment, False otherwise
        """
        return any(segment.equals(pos) for segment in self.segments)
    
    def move(self) -> None:
        """Move the snake one cell in the current direction.
        
        Adds a new head position in the current direction and removes the tail.
        This implements normal snake movement without growth.
        
        Requirements: 1.1, 1.2, 1.3, 1.5
        """
        # Get the movement vector for the current direction
        dx, dy = self.direction.to_vector()
        
        # Calculate new head position
        current_head = self.get_head()
        new_head = Position(current_head.x + dx, current_head.y + dy)
        
        # Add new head at the front
        self.segments.insert(0, new_head)
        
        # Remove the tail
        self.segments.pop()
    
    def grow(self) -> None:
        """Grow the snake by one segment.
        
        Adds a new head position in the current direction but keeps the tail.
        This implements snake growth when food is consumed.
        
        Requirements: 2.5
        """
        # Get the movement vector for the current direction
        dx, dy = self.direction.to_vector()
        
        # Calculate new head position
        current_head = self.get_head()
        new_head = Position(current_head.x + dx, current_head.y + dy)
        
        # Add new head at the front (tail stays)
        self.segments.insert(0, new_head)
    
    def set_direction(self, new_direction: Direction) -> None:
        """Set the snake's direction if the new direction is valid.
        
        The new direction is valid if it is not opposite to the current direction.
        Attempting to move in the opposite direction is ignored.
        
        Args:
            new_direction: The new Direction to set
            
        Requirements: 1.3
        """
        # Ignore if trying to move in the opposite direction
        if new_direction != self.direction.opposite():
            self.direction = new_direction
