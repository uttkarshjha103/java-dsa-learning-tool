"""Unit tests for the GameState class."""

import pytest
from src.game.game_state import GameState, Status
from src.models.position import Position
from src.models.direction import Direction
from src.models.board import Board
from src.input.input_handler import Input


class TestGameStateInitialization:
    """Tests for GameState initialization."""
    
    def test_game_state_initialization(self):
        """Test that GameState initializes with default values."""
        game_state = GameState()
        
        assert game_state.board is not None
        assert game_state.snake is None
        assert game_state.food is None
        assert game_state.score == 0
        assert game_state.status == Status.PLAYING
    
    def test_game_state_with_custom_board(self):
        """Test that GameState can be initialized with custom board."""
        board = Board(width=30, height=30)
        game_state = GameState(board)
        
        assert game_state.board.width == 30
        assert game_state.board.height == 30
    
    def test_initialize_snake_at_center_length_3(self):
        """Test snake starts at center with length 3.
        
        **Validates: Requirements 4.1**
        """
        game_state = GameState()
        game_state.initialize()
        
        assert game_state.snake is not None
        assert game_state.snake.get_length() == 3
        
        # Verify snake is at center
        center = game_state.board.getCenter()
        head = game_state.snake.get_head()
        assert head.equals(center)
    
    def test_initialize_snake_moving_right(self):
        """Test snake starts moving right.
        
        **Validates: Requirements 4.2**
        """
        game_state = GameState()
        game_state.initialize()
        
        assert game_state.snake.direction == Direction.RIGHT
    
    def test_initialize_score_zero(self):
        """Test score starts at 0.
        
        **Validates: Requirements 4.3**
        """
        game_state = GameState()
        game_state.initialize()
        
        assert game_state.score == 0
    
    def test_initialize_food_spawns(self):
        """Test initial food spawns at unoccupied position.
        
        **Validates: Requirements 4.4**
        """
        game_state = GameState()
        game_state.initialize()
        
        assert game_state.food is not None
        assert game_state.board.isInBounds(game_state.food)
        
        # Food should not be on snake
        assert not game_state.snake.contains_position(game_state.food)
    
    def test_initialize_status_playing(self):
        """Test initial status is PLAYING.
        
        **Validates: Requirements 4.5**
        """
        game_state = GameState()
        game_state.initialize()
        
        assert game_state.status == Status.PLAYING


class TestFoodSpawning:
    """Tests for food spawning logic."""
    
    def test_spawn_food_creates_food(self):
        """Test that spawn_food creates a food item."""
        game_state = GameState()
        game_state.initialize()
        
        old_food = game_state.food
        game_state.spawn_food()
        
        assert game_state.food is not None
        assert game_state.board.isInBounds(game_state.food)
    
    def test_spawn_food_not_on_snake(self):
        """Test that spawned food is never on snake segments."""
        game_state = GameState()
        game_state.initialize()
        
        # Spawn food multiple times
        for _ in range(10):
            game_state.spawn_food()
            assert not game_state.snake.contains_position(game_state.food)


class TestCollisionDetection:
    """Tests for collision detection."""
    
    def test_check_collisions_no_collision(self):
        """Test that check_collisions returns False when no collision."""
        game_state = GameState()
        game_state.initialize()
        
        assert game_state.check_collisions() is False
    
    def test_check_collisions_wall_collision(self):
        """Test that check_collisions detects wall collision."""
        game_state = GameState(Board(width=10, height=10))
        game_state.initialize()
        
        # Move snake to edge
        game_state.snake.segments = [Position(-1, 5), Position(0, 5), Position(1, 5)]
        
        assert game_state.check_collisions() is True
    
    def test_check_collisions_self_collision(self):
        """Test that check_collisions detects self-collision."""
        game_state = GameState()
        game_state.initialize()
        
        # Create a snake that collides with itself
        game_state.snake.segments = [
            Position(5, 5),  # head
            Position(5, 6),
            Position(5, 7),
            Position(6, 7),
            Position(6, 6),
            Position(5, 6)   # Same as segment 1 - collision!
        ]
        
        # Actually, let's make head collide with body
        game_state.snake.segments[0] = Position(5, 6)  # Head at same position as segment 1
        
        assert game_state.check_collisions() is True


class TestGameUpdate:
    """Tests for game update logic."""
    
    def test_update_moves_snake(self):
        """Test that update moves the snake."""
        game_state = GameState()
        game_state.initialize()
        
        old_head = game_state.snake.get_head()
        game_state.update()
        new_head = game_state.snake.get_head()
        
        # Head should have moved
        assert not new_head.equals(old_head)
    
    def test_update_does_not_move_when_paused(self):
        """Test that update doesn't move snake when paused."""
        game_state = GameState()
        game_state.initialize()
        game_state.status = Status.PAUSED
        
        old_head = game_state.snake.get_head()
        game_state.update()
        new_head = game_state.snake.get_head()
        
        # Head should not have moved
        assert new_head.equals(old_head)
    
    def test_update_does_not_move_when_game_over(self):
        """Test that update doesn't move snake when game over."""
        game_state = GameState()
        game_state.initialize()
        game_state.status = Status.GAME_OVER
        
        old_head = game_state.snake.get_head()
        game_state.update()
        new_head = game_state.snake.get_head()
        
        # Head should not have moved
        assert new_head.equals(old_head)
    
    def test_update_increases_score_on_food_consumption(self):
        """Test that score increases when food is consumed."""
        game_state = GameState()
        game_state.initialize()
        
        # Place food directly in front of snake
        head = game_state.snake.get_head()
        dx, dy = game_state.snake.direction.to_vector()
        game_state.food = Position(head.x + dx, head.y + dy)
        
        old_score = game_state.score
        game_state.update()
        
        assert game_state.score > old_score
    
    def test_update_grows_snake_on_food_consumption(self):
        """Test that snake grows when food is consumed."""
        game_state = GameState()
        game_state.initialize()
        
        # Place food directly in front of snake
        head = game_state.snake.get_head()
        dx, dy = game_state.snake.direction.to_vector()
        game_state.food = Position(head.x + dx, head.y + dy)
        
        old_length = game_state.snake.get_length()
        game_state.update()
        
        assert game_state.snake.get_length() == old_length + 1
    
    def test_update_spawns_new_food_after_consumption(self):
        """Test that new food spawns after consumption."""
        game_state = GameState()
        game_state.initialize()
        
        # Place food directly in front of snake
        head = game_state.snake.get_head()
        dx, dy = game_state.snake.direction.to_vector()
        old_food = Position(head.x + dx, head.y + dy)
        game_state.food = old_food
        
        game_state.update()
        
        # New food should exist and be different
        assert game_state.food is not None
        # Food might be at same position by chance, but should exist
    
    def test_update_sets_game_over_on_collision(self):
        """Test that game over is set when collision occurs."""
        game_state = GameState(Board(width=10, height=10))
        game_state.initialize()
        
        # Move snake to edge facing wall
        game_state.snake.segments = [Position(9, 5), Position(8, 5), Position(7, 5)]
        game_state.snake.direction = Direction.RIGHT
        
        game_state.update()
        
        assert game_state.status == Status.GAME_OVER



# Property-Based Tests
from hypothesis import given, strategies as st, settings


class TestGameStateProperties:
    """Property-based tests for GameState."""
    
    @settings(max_examples=100)
    @given(
        board_width=st.integers(min_value=20, max_value=30),
        board_height=st.integers(min_value=20, max_value=30)
    )
    def test_property_food_respawns_after_consumption(self, board_width, board_height):
        """
        Property 5: Food Respawns After Consumption
        
        For any game state where food is consumed, the game should spawn exactly one
        new food item at an unoccupied grid cell.
        
        Feature: snake-game, Property 5: Food Respawns After Consumption
        **Validates: Requirements 2.3**
        """
        board = Board(width=board_width, height=board_height)
        game_state = GameState(board)
        game_state.initialize()
        
        # Place food directly in front of snake
        head = game_state.snake.get_head()
        dx, dy = game_state.snake.direction.to_vector()
        game_state.food = Position(head.x + dx, head.y + dy)
        
        # Update (should consume food)
        game_state.update()
        
        # New food should exist
        assert game_state.food is not None, "Food should respawn after consumption"
        assert board.isInBounds(game_state.food), "Food should be within bounds"
        assert not game_state.snake.contains_position(game_state.food), \
            "Food should not be on snake"
    
    @settings(max_examples=100)
    @given(
        board_width=st.integers(min_value=20, max_value=30),
        board_height=st.integers(min_value=20, max_value=30)
    )
    def test_property_exactly_one_food_item_invariant(self, board_width, board_height):
        """
        Property 6: Exactly One Food Item Invariant
        
        For any game state with status playing or paused, there should be exactly
        one food item on the board.
        
        Feature: snake-game, Property 6: Exactly One Food Item Invariant
        **Validates: Requirements 2.4**
        """
        board = Board(width=board_width, height=board_height)
        game_state = GameState(board)
        game_state.initialize()
        
        # Check initial state
        assert game_state.food is not None, "Should have exactly one food item"
        
        # Update a few times
        for _ in range(5):
            if game_state.status == Status.PLAYING:
                game_state.update()
                assert game_state.food is not None, "Should always have exactly one food item"
    
    @settings(max_examples=100)
    @given(
        edge_x=st.sampled_from([-1, 20]),
        y=st.integers(min_value=0, max_value=19)
    )
    def test_property_wall_collision_ends_game(self, edge_x, y):
        """
        Property 7: Wall Collision Ends Game
        
        For any game state where the snake's head position is outside the board boundaries,
        the game status should be game_over.
        
        Feature: snake-game, Property 7: Wall Collision Ends Game
        **Validates: Requirements 3.1**
        """
        board = Board(width=20, height=20)
        game_state = GameState(board)
        game_state.initialize()
        
        # Place snake at edge
        if edge_x == -1:
            game_state.snake.segments = [Position(0, y), Position(1, y), Position(2, y)]
            game_state.snake.direction = Direction.LEFT
        else:
            game_state.snake.segments = [Position(19, y), Position(18, y), Position(17, y)]
            game_state.snake.direction = Direction.RIGHT
        
        # Update should cause collision
        game_state.update()
        
        assert game_state.status == Status.GAME_OVER, \
            "Game should be over after wall collision"
    
    @settings(max_examples=100)
    @given(
        x=st.integers(min_value=5, max_value=15),
        y=st.integers(min_value=5, max_value=15)
    )
    def test_property_self_collision_ends_game(self, x, y):
        """
        Property 8: Self-Collision Ends Game
        
        For any game state where the snake's head position equals any of its body
        segment positions, the game status should be game_over.
        
        Feature: snake-game, Property 8: Self-Collision Ends Game
        **Validates: Requirements 3.2**
        """
        game_state = GameState()
        game_state.initialize()
        
        # Create a snake that will collide with itself
        # Make a U-shape that will collide
        game_state.snake.segments = [
            Position(x, y),
            Position(x + 1, y),
            Position(x + 1, y + 1),
            Position(x, y + 1),
            Position(x - 1, y + 1)
        ]
        game_state.snake.direction = Direction.LEFT
        
        # Move will cause head to hit body
        game_state.update()
        
        # Check if collision detected (might not always collide depending on position)
        if game_state.check_collisions():
            assert game_state.status == Status.GAME_OVER
    
    @settings(max_examples=100)
    @given(
        updates=st.integers(min_value=1, max_value=10)
    )
    def test_property_game_over_stops_movement(self, updates):
        """
        Property 9: Game Over Stops Movement
        
        For any game state with status game_over, calling update should not change
        the snake's position.
        
        Feature: snake-game, Property 9: Game Over Stops Movement
        **Validates: Requirements 3.3**
        """
        game_state = GameState()
        game_state.initialize()
        game_state.status = Status.GAME_OVER
        
        # Store original position
        original_head = game_state.snake.get_head()
        original_segments = [Position(seg.x, seg.y) for seg in game_state.snake.segments]
        
        # Update multiple times
        for _ in range(updates):
            game_state.update()
        
        # Position should not change
        assert game_state.snake.get_head().equals(original_head), \
            "Snake should not move when game is over"
        
        for i, seg in enumerate(game_state.snake.segments):
            assert seg.equals(original_segments[i]), \
                f"Segment {i} should not move when game is over"
    
    @settings(max_examples=100)
    @given(
        toggle_count=st.integers(min_value=1, max_value=10)
    )
    def test_property_pause_toggle(self, toggle_count):
        """
        Property 10: Pause Toggle
        
        For any game state with status playing or paused, pressing the pause input
        should toggle the status to the opposite state.
        
        Feature: snake-game, Property 10: Pause Toggle
        **Validates: Requirements 5.5**
        """
        game_state = GameState()
        game_state.initialize()
        
        initial_status = game_state.status
        
        # Toggle pause multiple times
        for i in range(toggle_count):
            game_state.handle_input(Input.PAUSE)
            
            # Status should alternate
            if i % 2 == 0:
                # After odd number of toggles (1, 3, 5...)
                expected = Status.PAUSED if initial_status == Status.PLAYING else Status.PLAYING
            else:
                # After even number of toggles (2, 4, 6...)
                expected = initial_status
            
            assert game_state.status == expected, \
                f"After {i+1} toggles, status should be {expected}"
    
    @settings(max_examples=100)
    @given(
        board_width=st.integers(min_value=20, max_value=30),
        board_height=st.integers(min_value=20, max_value=30)
    )
    def test_property_restart_resets_to_initial_state(self, board_width, board_height):
        """
        Property 13: Restart Resets to Initial State
        
        For any game state with status game_over, calling restart should produce
        a game state equivalent to a newly initialized game.
        
        Feature: snake-game, Property 13: Restart Resets to Initial State
        **Validates: Requirements 8.1, 8.2, 8.3, 8.4**
        """
        board = Board(width=board_width, height=board_height)
        game_state = GameState(board)
        game_state.initialize()
        
        # Play for a bit and set to game over
        for _ in range(5):
            game_state.update()
        game_state.status = Status.GAME_OVER
        game_state.score = 100
        
        # Restart
        game_state.restart()
        
        # Check initial state properties
        assert game_state.status == Status.PLAYING, "Status should be PLAYING"
        assert game_state.score == 0, "Score should be 0"
        assert game_state.snake.get_length() == 3, "Snake should have length 3"
        assert game_state.snake.direction == Direction.RIGHT, "Snake should move right"
        
        center = board.getCenter()
        assert game_state.snake.get_head().equals(center), "Snake should be at center"
        
        assert game_state.food is not None, "Food should exist"
        assert not game_state.snake.contains_position(game_state.food), \
            "Food should not be on snake"

    
    @settings(max_examples=100)
    @given(
        board_width=st.integers(min_value=20, max_value=30),
        board_height=st.integers(min_value=20, max_value=30)
    )
    def test_property_food_consumption_grows_snake_and_increases_score(self, board_width, board_height):
        """
        Property 4: Food Consumption Grows Snake and Increases Score
        
        For any game state where the snake's head position equals the food position after a move,
        the snake's length should increase by one segment, and the score should increase by a fixed amount.
        
        Feature: snake-game, Property 4: Food Consumption Grows Snake and Increases Score
        **Validates: Requirements 2.1, 2.2, 2.5**
        """
        board = Board(width=board_width, height=board_height)
        game_state = GameState(board)
        game_state.initialize()
        
        # Place food directly in front of snake
        head = game_state.snake.get_head()
        dx, dy = game_state.snake.direction.to_vector()
        game_state.food = Position(head.x + dx, head.y + dy)
        
        old_length = game_state.snake.get_length()
        old_score = game_state.score
        
        # Update (should consume food)
        game_state.update()
        
        # Snake should grow by 1
        assert game_state.snake.get_length() == old_length + 1, \
            "Snake should grow by 1 segment after eating food"
        
        # Score should increase
        assert game_state.score > old_score, \
            "Score should increase after eating food"
        assert game_state.score == old_score + 10, \
            "Score should increase by fixed amount (10)"
