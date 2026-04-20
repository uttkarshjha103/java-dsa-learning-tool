"""Position class for representing grid coordinates in the snake game."""


class Position:
    """Represents a grid coordinate on the game board.
    
    Attributes:
        x: The x-coordinate (column) on the grid
        y: The y-coordinate (row) on the grid
    """
    
    def __init__(self, x: int, y: int):
        """Initialize a Position with x and y coordinates.
        
        Args:
            x: The x-coordinate (integer)
            y: The y-coordinate (integer)
        """
        self.x = x
        self.y = y
    
    def equals(self, other: 'Position') -> bool:
        """Check if this position equals another position.
        
        Args:
            other: Another Position object to compare with
            
        Returns:
            True if both x and y coordinates are equal, False otherwise
        """
        if not isinstance(other, Position):
            return False
        return self.x == other.x and self.y == other.y
    
    def __eq__(self, other) -> bool:
        """Equality operator for Position objects.
        
        Args:
            other: Another object to compare with
            
        Returns:
            True if both positions have equal coordinates, False otherwise
        """
        if not isinstance(other, Position):
            return False
        return self.x == other.x and self.y == other.y
    
    def __hash__(self) -> int:
        """Hash function for Position objects to enable use in sets and dicts.
        
        Returns:
            Hash value based on x and y coordinates
        """
        return hash((self.x, self.y))
    
    def __repr__(self) -> str:
        """String representation of Position for debugging.
        
        Returns:
            String representation in format "Position(x, y)"
        """
        return f"Position({self.x}, {self.y})"
