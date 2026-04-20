"""Unit tests for the Board class."""

import pytest
from src.models.board import Board
from src.models.position import Position


class TestBoard:
    """Test suite for Board class."""
    
    def test_board_default_dimensions(self):
        """Test that Board initializes with default 20x20 dimensions."""
        board = Board()
        assert board.width == 20
        assert board.height == 20
    
    def test_board_custom_dimensions(self):
        """Test that Board initializes with custom dimensions."""
        board = Board(width=30, height=25)
        assert board.width == 30
        assert board.height == 25
    
    def test_board_dimensions_at_least_20x20(self):
        """Test that default board dimensions are at least 20x20.
        
        **Validates: Requirements 7.1, 7.2**
        """
        board = Board()
        assert board.width >= 20, "Board width should be at least 20"
        assert board.height >= 20, "Board height should be at least 20"
    
    def test_isInBounds_valid_positions(self):
        """Test isInBounds correctly identifies valid positions.
        
        **Validates: Requirements 7.3**
        """
        board = Board(width=20, height=20)
        
        # Test corners
        assert board.isInBounds(Position(0, 0)) is True
        assert board.isInBounds(Position(19, 19)) is True
        assert board.isInBounds(Position(0, 19)) is True
        assert board.isInBounds(Position(19, 0)) is True
        
        # Test middle positions
        assert board.isInBounds(Position(10, 10)) is True
        assert board.isInBounds(Position(5, 15)) is True
    
    def test_isInBounds_invalid_positions(self):
        """Test isInBounds correctly identifies invalid positions.
        
        **Validates: Requirements 7.3**
        """
        board = Board(width=20, height=20)
        
        # Test out of bounds positions
        assert board.isInBounds(Position(-1, 0)) is False
        assert board.isInBounds(Position(0, -1)) is False
        assert board.isInBounds(Position(20, 10)) is False
        assert board.isInBounds(Position(10, 20)) is False
        assert board.isInBounds(Position(-5, -5)) is False
        assert board.isInBounds(Position(25, 25)) is False
    
    def test_getCenter_returns_correct_position(self):
        """Test getCenter returns the correct center position.
        
        **Validates: Requirements 7.4**
        """
        # Test with default 20x20 board
        board = Board(width=20, height=20)
        center = board.getCenter()
        assert center.x == 10
        assert center.y == 10
        
        # Test with custom dimensions
        board2 = Board(width=30, height=40)
        center2 = board2.getCenter()
        assert center2.x == 15
        assert center2.y == 20
        
        # Test with odd dimensions
        board3 = Board(width=21, height=21)
        center3 = board3.getCenter()
        assert center3.x == 10
        assert center3.y == 10
    
    def test_getRandomEmptyPosition_no_occupied(self):
        """Test getRandomEmptyPosition returns a valid position when no positions are occupied."""
        board = Board(width=20, height=20)
        pos = board.getRandomEmptyPosition()
        
        # Verify the position is within bounds
        assert board.isInBounds(pos) is True
    
    def test_getRandomEmptyPosition_with_occupied(self):
        """Test getRandomEmptyPosition avoids occupied positions."""
        board = Board(width=5, height=5)
        
        # Occupy most positions except one
        occupied = [Position(x, y) for x in range(5) for y in range(5) if not (x == 2 and y == 2)]
        
        # Get random empty position
        pos = board.getRandomEmptyPosition(occupied)
        
        # Should return the only empty position
        assert pos == Position(2, 2)
    
    def test_getRandomEmptyPosition_multiple_calls_vary(self):
        """Test that getRandomEmptyPosition returns different positions over multiple calls."""
        board = Board(width=20, height=20)
        
        # Generate multiple random positions
        positions = [board.getRandomEmptyPosition() for _ in range(10)]
        
        # With a 20x20 board (400 positions), we should get at least some variety
        unique_positions = set(positions)
        assert len(unique_positions) > 1, "Random positions should vary"
    
    def test_getRandomEmptyPosition_no_empty_positions(self):
        """Test getRandomEmptyPosition raises error when no empty positions available."""
        board = Board(width=3, height=3)
        
        # Occupy all positions
        occupied = [Position(x, y) for x in range(3) for y in range(3)]
        
        # Should raise ValueError
        with pytest.raises(ValueError, match="No empty positions available"):
            board.getRandomEmptyPosition(occupied)
    
    def test_getRandomEmptyPosition_returns_position_not_in_occupied(self):
        """Test that getRandomEmptyPosition never returns an occupied position."""
        board = Board(width=10, height=10)
        
        # Create some occupied positions
        occupied = [Position(0, 0), Position(5, 5), Position(9, 9)]
        
        # Get multiple random positions
        for _ in range(20):
            pos = board.getRandomEmptyPosition(occupied)
            assert pos not in occupied, f"Position {pos} should not be in occupied list"
            assert board.isInBounds(pos), f"Position {pos} should be within bounds"
