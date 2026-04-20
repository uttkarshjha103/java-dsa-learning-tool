"""Unit tests for the Position class."""

import pytest
from hypothesis import given, strategies as st
from src.models.position import Position


class TestPosition:
    """Test suite for Position class."""
    
    def test_position_initialization(self):
        """Test that Position initializes with correct x and y coordinates."""
        pos = Position(5, 10)
        assert pos.x == 5
        assert pos.y == 10
    
    def test_position_equals_method(self):
        """Test the equals method for position comparison."""
        pos1 = Position(3, 4)
        pos2 = Position(3, 4)
        pos3 = Position(5, 6)
        
        assert pos1.equals(pos2) is True
        assert pos1.equals(pos3) is False
    
    def test_position_equals_with_non_position(self):
        """Test equals method returns False for non-Position objects."""
        pos = Position(1, 2)
        assert pos.equals("not a position") is False
        assert pos.equals(None) is False
        assert pos.equals(42) is False
    
    def test_position_equality_operator(self):
        """Test the __eq__ operator for position comparison."""
        pos1 = Position(7, 8)
        pos2 = Position(7, 8)
        pos3 = Position(9, 10)
        
        assert pos1 == pos2
        assert not (pos1 == pos3)
    
    def test_position_equality_with_non_position(self):
        """Test __eq__ operator returns False for non-Position objects."""
        pos = Position(1, 2)
        assert not (pos == "not a position")
        assert not (pos == None)
        assert not (pos == 42)
    
    def test_position_hash(self):
        """Test that Position objects can be hashed for use in sets and dicts."""
        pos1 = Position(2, 3)
        pos2 = Position(2, 3)
        pos3 = Position(4, 5)
        
        # Same positions should have same hash
        assert hash(pos1) == hash(pos2)
        
        # Different positions should (likely) have different hashes
        # Note: hash collisions are possible but unlikely for simple coordinates
        assert hash(pos1) != hash(pos3)
    
    def test_position_in_set(self):
        """Test that Position objects work correctly in sets."""
        pos1 = Position(1, 1)
        pos2 = Position(1, 1)
        pos3 = Position(2, 2)
        
        position_set = {pos1, pos2, pos3}
        
        # pos1 and pos2 are equal, so set should only contain 2 unique positions
        assert len(position_set) == 2
        assert pos1 in position_set
        assert pos3 in position_set
    
    def test_position_as_dict_key(self):
        """Test that Position objects can be used as dictionary keys."""
        pos1 = Position(0, 0)
        pos2 = Position(0, 0)
        pos3 = Position(1, 1)
        
        position_dict = {pos1: "origin", pos3: "diagonal"}
        
        # pos2 equals pos1, so it should access the same dict entry
        assert position_dict[pos2] == "origin"
        assert position_dict[pos3] == "diagonal"
        assert len(position_dict) == 2
    
    def test_position_repr(self):
        """Test the string representation of Position."""
        pos = Position(15, 20)
        assert repr(pos) == "Position(15, 20)"
    
    def test_position_with_negative_coordinates(self):
        """Test that Position can handle negative coordinates."""
        pos = Position(-5, -10)
        assert pos.x == -5
        assert pos.y == -10
    
    def test_position_with_zero_coordinates(self):
        """Test that Position can handle zero coordinates."""
        pos = Position(0, 0)
        assert pos.x == 0
        assert pos.y == 0


# Property-Based Tests

class TestPositionProperties:
    """Property-based tests for Position class."""
    
    @given(x=st.integers(), y=st.integers())
    def test_property_grid_based_coordinates(self, x, y):
        """
        Property 12: Grid-Based Coordinates
        
        For any position in the game (snake segments or food), 
        the coordinates should be integers representing grid cells.
        
        **Validates: Requirements 7.4**
        """
        # Feature: snake-game, Property 12: Grid-Based Coordinates
        
        # Create a position with the generated coordinates
        pos = Position(x, y)
        
        # Verify that the stored coordinates are integers
        assert isinstance(pos.x, int), f"x coordinate {pos.x} is not an integer"
        assert isinstance(pos.y, int), f"y coordinate {pos.y} is not an integer"
        
        # Verify that the coordinates match what was passed in
        assert pos.x == x, f"x coordinate {pos.x} does not match input {x}"
        assert pos.y == y, f"y coordinate {pos.y} does not match input {y}"
