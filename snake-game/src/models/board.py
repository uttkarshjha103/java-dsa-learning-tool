"""Board class for managing the game board dimensions and boundaries."""

import random
from typing import List, Optional
from .position import Position


class Board:
    """Manages the game board dimensions and boundary checking.
    
    Attributes:
        width: The width of the board in grid cells
        height: The height of the board in grid cells
    """
    
    def __init__(self, width: int = 20, height: int = 20):
        """Initialize a Board with configurable dimensions.
        
        Args:
            width: The width of the board (default 20)
            height: The height of the board (default 20)
        """
        self.width = width
        self.height = height
    
    def isInBounds(self, pos: Position) -> bool:
        """Check if a position is within the board boundaries.
        
        Args:
            pos: The Position to check
            
        Returns:
            True if the position is within bounds, False otherwise
        """
        return 0 <= pos.x < self.width and 0 <= pos.y < self.height
    
    def getCenter(self) -> Position:
        """Get the center position of the board.
        
        Returns:
            Position representing the center of the board
        """
        return Position(self.width // 2, self.height // 2)
    
    def getRandomEmptyPosition(self, occupied_positions: Optional[List[Position]] = None) -> Position:
        """Get a random empty position on the board.
        
        Args:
            occupied_positions: List of positions that are already occupied (optional)
            
        Returns:
            A random Position that is not in the occupied_positions list
        """
        if occupied_positions is None:
            occupied_positions = []
        
        # Create a set of occupied positions for faster lookup
        occupied_set = set(occupied_positions)
        
        # Generate all possible positions
        all_positions = [
            Position(x, y) 
            for x in range(self.width) 
            for y in range(self.height)
        ]
        
        # Filter out occupied positions
        empty_positions = [pos for pos in all_positions if pos not in occupied_set]
        
        # If no empty positions available, raise an error
        if not empty_positions:
            raise ValueError("No empty positions available on the board")
        
        # Return a random empty position
        return random.choice(empty_positions)
