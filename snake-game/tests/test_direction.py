"""Unit tests for the Direction enum."""

import pytest
from src.models.direction import Direction


class TestDirection:
    """Test suite for Direction enum."""
    
    def test_direction_enum_values(self):
        """Test that Direction enum has all required values."""
        assert Direction.UP is not None
        assert Direction.DOWN is not None
        assert Direction.LEFT is not None
        assert Direction.RIGHT is not None
    
    def test_opposite_up_down(self):
        """Test that UP and DOWN are opposites."""
        assert Direction.UP.opposite() == Direction.DOWN
        assert Direction.DOWN.opposite() == Direction.UP
    
    def test_opposite_left_right(self):
        """Test that LEFT and RIGHT are opposites."""
        assert Direction.LEFT.opposite() == Direction.RIGHT
        assert Direction.RIGHT.opposite() == Direction.LEFT
    
    def test_opposite_is_reversible(self):
        """Test that calling opposite twice returns the original direction."""
        assert Direction.UP.opposite().opposite() == Direction.UP
        assert Direction.DOWN.opposite().opposite() == Direction.DOWN
        assert Direction.LEFT.opposite().opposite() == Direction.LEFT
        assert Direction.RIGHT.opposite().opposite() == Direction.RIGHT
    
    def test_to_vector_up(self):
        """Test that UP returns correct movement vector (0, -1)."""
        assert Direction.UP.to_vector() == (0, -1)
    
    def test_to_vector_down(self):
        """Test that DOWN returns correct movement vector (0, 1)."""
        assert Direction.DOWN.to_vector() == (0, 1)
    
    def test_to_vector_left(self):
        """Test that LEFT returns correct movement vector (-1, 0)."""
        assert Direction.LEFT.to_vector() == (-1, 0)
    
    def test_to_vector_right(self):
        """Test that RIGHT returns correct movement vector (1, 0)."""
        assert Direction.RIGHT.to_vector() == (1, 0)
    
    def test_to_vector_returns_tuple(self):
        """Test that to_vector returns a tuple of two integers."""
        for direction in Direction:
            vector = direction.to_vector()
            assert isinstance(vector, tuple)
            assert len(vector) == 2
            assert isinstance(vector[0], int)
            assert isinstance(vector[1], int)
    
    def test_opposite_vectors_cancel(self):
        """Test that opposite directions have vectors that cancel out."""
        for direction in Direction:
            opposite_dir = direction.opposite()
            dx1, dy1 = direction.to_vector()
            dx2, dy2 = opposite_dir.to_vector()
            
            # Opposite vectors should sum to (0, 0)
            assert dx1 + dx2 == 0
            assert dy1 + dy2 == 0
