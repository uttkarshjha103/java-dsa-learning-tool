"""Unit tests for the Snake class."""

import pytest
from src.models.snake import Snake
from src.models.position import Position
from src.models.direction import Direction


class TestSnakeInitialization:
    """Tests for Snake initialization."""
    
    def test_snake_initialization_with_segments(self):
        """Test that snake can be initialized with segments and direction."""
        segments = [Position(5, 5), Position(4, 5), Position(3, 5)]
        snake = Snake(segments, Direction.RIGHT)
        
        assert snake.segments == segments
        assert snake.direction == Direction.RIGHT
    
    def test_snake_initialization_empty_segments_raises_error(self):
        """Test that initializing snake with empty segments raises ValueError."""
        with pytest.raises(ValueError, match="Snake must have at least one segment"):
            Snake([], Direction.RIGHT)


class TestSnakeGetters:
    """Tests for Snake getter methods."""
    
    def test_get_head_returns_first_segment(self):
        """Test that get_head returns the first segment (head)."""
        segments = [Position(5, 5), Position(4, 5), Position(3, 5)]
        snake = Snake(segments, Direction.RIGHT)
        
        head = snake.get_head()
        assert head.equals(Position(5, 5))
    
    def test_get_tail_returns_last_segment(self):
        """Test that get_tail returns the last segment (tail)."""
        segments = [Position(5, 5), Position(4, 5), Position(3, 5)]
        snake = Snake(segments, Direction.RIGHT)
        
        tail = snake.get_tail()
        assert tail.equals(Position(3, 5))
    
    def test_get_length_returns_segment_count(self):
        """Test that get_length returns the number of segments."""
        segments = [Position(5, 5), Position(4, 5), Position(3, 5)]
        snake = Snake(segments, Direction.RIGHT)
        
        assert snake.get_length() == 3
    
    def test_get_length_single_segment(self):
        """Test get_length with a single segment snake."""
        segments = [Position(5, 5)]
        snake = Snake(segments, Direction.RIGHT)
        
        assert snake.get_length() == 1


class TestSnakeContainsPosition:
    """Tests for Snake contains_position method."""
    
    def test_contains_position_returns_true_for_head(self):
        """Test that contains_position returns True for head position."""
        segments = [Position(5, 5), Position(4, 5), Position(3, 5)]
        snake = Snake(segments, Direction.RIGHT)
        
        assert snake.contains_position(Position(5, 5)) is True
    
    def test_contains_position_returns_true_for_tail(self):
        """Test that contains_position returns True for tail position."""
        segments = [Position(5, 5), Position(4, 5), Position(3, 5)]
        snake = Snake(segments, Direction.RIGHT)
        
        assert snake.contains_position(Position(3, 5)) is True
    
    def test_contains_position_returns_true_for_middle_segment(self):
        """Test that contains_position returns True for middle segment."""
        segments = [Position(5, 5), Position(4, 5), Position(3, 5)]
        snake = Snake(segments, Direction.RIGHT)
        
        assert snake.contains_position(Position(4, 5)) is True
    
    def test_contains_position_returns_false_for_empty_position(self):
        """Test that contains_position returns False for position not in snake."""
        segments = [Position(5, 5), Position(4, 5), Position(3, 5)]
        snake = Snake(segments, Direction.RIGHT)
        
        assert snake.contains_position(Position(10, 10)) is False
        assert snake.contains_position(Position(0, 0)) is False


class TestSnakeMove:
    """Tests for Snake move method."""
    
    def test_move_right_adds_new_head_and_removes_tail(self):
        """Test that move adds new head in direction and removes tail."""
        segments = [Position(5, 5), Position(4, 5), Position(3, 5)]
        snake = Snake(segments, Direction.RIGHT)
        
        snake.move()
        
        # New head should be at (6, 5)
        assert snake.get_head().equals(Position(6, 5))
        # Length should remain the same
        assert snake.get_length() == 3
        # Tail should have moved forward
        assert snake.get_tail().equals(Position(4, 5))
        # Check all segments
        assert snake.segments[0].equals(Position(6, 5))
        assert snake.segments[1].equals(Position(5, 5))
        assert snake.segments[2].equals(Position(4, 5))
    
    def test_move_left(self):
        """Test move in left direction."""
        segments = [Position(5, 5), Position(6, 5), Position(7, 5)]
        snake = Snake(segments, Direction.LEFT)
        
        snake.move()
        
        assert snake.get_head().equals(Position(4, 5))
        assert snake.get_length() == 3
        assert snake.segments[0].equals(Position(4, 5))
        assert snake.segments[1].equals(Position(5, 5))
        assert snake.segments[2].equals(Position(6, 5))
    
    def test_move_up(self):
        """Test move in up direction."""
        segments = [Position(5, 5), Position(5, 6), Position(5, 7)]
        snake = Snake(segments, Direction.UP)
        
        snake.move()
        
        assert snake.get_head().equals(Position(5, 4))
        assert snake.get_length() == 3
        assert snake.segments[0].equals(Position(5, 4))
        assert snake.segments[1].equals(Position(5, 5))
        assert snake.segments[2].equals(Position(5, 6))
    
    def test_move_down(self):
        """Test move in down direction."""
        segments = [Position(5, 5), Position(5, 4), Position(5, 3)]
        snake = Snake(segments, Direction.DOWN)
        
        snake.move()
        
        assert snake.get_head().equals(Position(5, 6))
        assert snake.get_length() == 3
        assert snake.segments[0].equals(Position(5, 6))
        assert snake.segments[1].equals(Position(5, 5))
        assert snake.segments[2].equals(Position(5, 4))
    
    def test_move_single_segment_snake(self):
        """Test move with a single segment snake."""
        segments = [Position(5, 5)]
        snake = Snake(segments, Direction.RIGHT)
        
        snake.move()
        
        assert snake.get_head().equals(Position(6, 5))
        assert snake.get_length() == 1


class TestSnakeGrow:
    """Tests for Snake grow method."""
    
    def test_grow_adds_new_head_keeps_tail(self):
        """Test that grow adds new head but keeps tail."""
        segments = [Position(5, 5), Position(4, 5), Position(3, 5)]
        snake = Snake(segments, Direction.RIGHT)
        
        snake.grow()
        
        # New head should be at (6, 5)
        assert snake.get_head().equals(Position(6, 5))
        # Length should increase by 1
        assert snake.get_length() == 4
        # Tail should remain the same
        assert snake.get_tail().equals(Position(3, 5))
        # Check all segments
        assert snake.segments[0].equals(Position(6, 5))
        assert snake.segments[1].equals(Position(5, 5))
        assert snake.segments[2].equals(Position(4, 5))
        assert snake.segments[3].equals(Position(3, 5))
    
    def test_grow_left(self):
        """Test grow in left direction."""
        segments = [Position(5, 5), Position(6, 5)]
        snake = Snake(segments, Direction.LEFT)
        
        snake.grow()
        
        assert snake.get_head().equals(Position(4, 5))
        assert snake.get_length() == 3
        assert snake.get_tail().equals(Position(6, 5))
    
    def test_grow_up(self):
        """Test grow in up direction."""
        segments = [Position(5, 5), Position(5, 6)]
        snake = Snake(segments, Direction.UP)
        
        snake.grow()
        
        assert snake.get_head().equals(Position(5, 4))
        assert snake.get_length() == 3
        assert snake.get_tail().equals(Position(5, 6))
    
    def test_grow_down(self):
        """Test grow in down direction."""
        segments = [Position(5, 5), Position(5, 4)]
        snake = Snake(segments, Direction.DOWN)
        
        snake.grow()
        
        assert snake.get_head().equals(Position(5, 6))
        assert snake.get_length() == 3
        assert snake.get_tail().equals(Position(5, 4))
    
    def test_grow_multiple_times(self):
        """Test growing snake multiple times."""
        segments = [Position(5, 5), Position(4, 5)]
        snake = Snake(segments, Direction.RIGHT)
        
        initial_length = snake.get_length()
        snake.grow()
        snake.grow()
        snake.grow()
        
        assert snake.get_length() == initial_length + 3


class TestSnakeSetDirection:
    """Tests for Snake set_direction method."""
    
    def test_set_direction_valid_change(self):
        """Test that valid direction changes are applied."""
        segments = [Position(5, 5), Position(4, 5), Position(3, 5)]
        snake = Snake(segments, Direction.RIGHT)
        
        snake.set_direction(Direction.UP)
        assert snake.direction == Direction.UP
        
        snake.set_direction(Direction.LEFT)
        assert snake.direction == Direction.LEFT
        
        snake.set_direction(Direction.DOWN)
        assert snake.direction == Direction.DOWN
    
    def test_set_direction_opposite_ignored(self):
        """Test that opposite direction changes are ignored."""
        segments = [Position(5, 5), Position(4, 5), Position(3, 5)]
        snake = Snake(segments, Direction.RIGHT)
        
        # Try to set opposite direction (LEFT)
        snake.set_direction(Direction.LEFT)
        # Direction should remain RIGHT
        assert snake.direction == Direction.RIGHT
    
    def test_set_direction_opposite_ignored_all_directions(self):
        """Test opposite direction ignored for all directions."""
        segments = [Position(5, 5), Position(4, 5), Position(3, 5)]
        
        # Test UP -> DOWN (opposite)
        snake = Snake(segments.copy(), Direction.UP)
        snake.set_direction(Direction.DOWN)
        assert snake.direction == Direction.UP
        
        # Test DOWN -> UP (opposite)
        snake = Snake(segments.copy(), Direction.DOWN)
        snake.set_direction(Direction.UP)
        assert snake.direction == Direction.DOWN
        
        # Test LEFT -> RIGHT (opposite)
        snake = Snake(segments.copy(), Direction.LEFT)
        snake.set_direction(Direction.RIGHT)
        assert snake.direction == Direction.LEFT
        
        # Test RIGHT -> LEFT (opposite)
        snake = Snake(segments.copy(), Direction.RIGHT)
        snake.set_direction(Direction.LEFT)
        assert snake.direction == Direction.RIGHT
    
    def test_set_direction_same_direction_allowed(self):
        """Test that setting the same direction is allowed."""
        segments = [Position(5, 5), Position(4, 5), Position(3, 5)]
        snake = Snake(segments, Direction.RIGHT)
        
        snake.set_direction(Direction.RIGHT)
        assert snake.direction == Direction.RIGHT
    
    def test_set_direction_perpendicular_changes(self):
        """Test that perpendicular direction changes work."""
        segments = [Position(5, 5), Position(4, 5), Position(3, 5)]
        snake = Snake(segments, Direction.RIGHT)
        
        # RIGHT -> UP (perpendicular)
        snake.set_direction(Direction.UP)
        assert snake.direction == Direction.UP
        
        # UP -> RIGHT (perpendicular)
        snake.set_direction(Direction.RIGHT)
        assert snake.direction == Direction.RIGHT
        
        # RIGHT -> DOWN (perpendicular)
        snake.set_direction(Direction.DOWN)
        assert snake.direction == Direction.DOWN


# Property-Based Tests
from hypothesis import given, strategies as st, settings


class TestSnakeProperties:
    """Property-based tests for Snake class."""
    
    @settings(max_examples=100)
    @given(
        start_x=st.integers(min_value=5, max_value=15),
        start_y=st.integers(min_value=5, max_value=15),
        length=st.integers(min_value=1, max_value=5),
        direction=st.sampled_from([Direction.UP, Direction.DOWN, Direction.LEFT, Direction.RIGHT])
    )
    def test_property_snake_movement_advances_one_cell(self, start_x, start_y, length, direction):
        """
        Property 1: Snake Movement Advances One Cell
        
        For any game state in playing status, when the game updates (one tick),
        the snake's head should move exactly one grid cell in the current direction,
        and each body segment should occupy the previous position of the segment in front of it.
        
        Feature: snake-game, Property 1: Snake Movement Advances One Cell
        **Validates: Requirements 1.1, 1.4, 1.5**
        """
        # Create a snake with specified length moving in specified direction
        segments = [Position(start_x, start_y)]
        dx, dy = direction.to_vector()
        
        # Build snake body extending backwards from head
        for i in range(1, length):
            prev = segments[-1]
            segments.append(Position(prev.x - dx, prev.y - dy))
        
        snake = Snake(segments.copy(), direction)
        
        # Store original positions
        original_head = snake.get_head()
        original_segments = [Position(seg.x, seg.y) for seg in snake.segments]
        original_length = snake.get_length()
        
        # Move the snake
        snake.move()
        
        # Verify head moved exactly one cell in the direction
        new_head = snake.get_head()
        expected_head_x = original_head.x + dx
        expected_head_y = original_head.y + dy
        
        assert new_head.x == expected_head_x, f"Head x should move by {dx}"
        assert new_head.y == expected_head_y, f"Head y should move by {dy}"
        
        # Verify each body segment occupies the previous position of the segment in front
        for i in range(1, len(snake.segments)):
            assert snake.segments[i].equals(original_segments[i - 1]), \
                f"Segment {i} should occupy previous position of segment {i-1}"
        
        # Verify length remains the same (move doesn't grow)
        assert snake.get_length() == original_length, "Snake length should remain constant during move"

    
    @settings(max_examples=100)
    @given(
        start_x=st.integers(min_value=5, max_value=15),
        start_y=st.integers(min_value=5, max_value=15),
        current_dir=st.sampled_from([Direction.UP, Direction.DOWN, Direction.LEFT, Direction.RIGHT]),
        new_dir=st.sampled_from([Direction.UP, Direction.DOWN, Direction.LEFT, Direction.RIGHT])
    )
    def test_property_valid_direction_changes(self, start_x, start_y, current_dir, new_dir):
        """
        Property 2: Valid Direction Changes
        
        For any game state and any direction input that is not opposite to the current direction,
        setting the direction should update the snake's direction to the new value.
        
        Feature: snake-game, Property 2: Valid Direction Changes
        **Validates: Requirements 1.2, 5.1, 5.2, 5.3, 5.4**
        """
        # Create a simple snake
        segments = [Position(start_x, start_y), Position(start_x - 1, start_y)]
        snake = Snake(segments, current_dir)
        
        # Try to set the new direction
        snake.set_direction(new_dir)
        
        # If new direction is not opposite to current, it should be set
        if new_dir != current_dir.opposite():
            assert snake.direction == new_dir, \
                f"Direction should change from {current_dir} to {new_dir}"
        else:
            # If opposite, direction should remain unchanged
            assert snake.direction == current_dir, \
                f"Direction should remain {current_dir} when trying to set opposite {new_dir}"

    
    @settings(max_examples=100)
    @given(
        start_x=st.integers(min_value=5, max_value=15),
        start_y=st.integers(min_value=5, max_value=15),
        direction=st.sampled_from([Direction.UP, Direction.DOWN, Direction.LEFT, Direction.RIGHT])
    )
    def test_property_opposite_direction_ignored(self, start_x, start_y, direction):
        """
        Property 3: Opposite Direction Ignored
        
        For any snake moving in a direction, attempting to change to the opposite direction
        should leave the snake's direction unchanged.
        
        Feature: snake-game, Property 3: Opposite Direction Ignored
        **Validates: Requirements 1.3**
        """
        # Create a simple snake
        segments = [Position(start_x, start_y), Position(start_x - 1, start_y)]
        snake = Snake(segments, direction)
        
        # Store original direction
        original_direction = snake.direction
        
        # Try to set opposite direction
        opposite_dir = direction.opposite()
        snake.set_direction(opposite_dir)
        
        # Direction should remain unchanged
        assert snake.direction == original_direction, \
            f"Direction should remain {original_direction} when trying to set opposite {opposite_dir}"
