"""GameState class for managing the complete game state."""

from enum import Enum
from typing import Optional
from ..models.position import Position
from ..models.direction import Direction
from ..models.snake import Snake
from ..models.board import Board


class Status(Enum):
    """Game status enumeration."""
    PLAYING = "PLAYING"
    PAUSED = "PAUSED"
    GAME_OVER = "GAME_OVER"


class GameState:
    """Manages the complete game state including snake, food, score, and status.
    
    Attributes:
        snake: The Snake object
        food: Position of the food item
        score: Current game score
        status: Current game status (PLAYING, PAUSED, GAME_OVER)
        board: The Board object
    """
    
    def __init__(self, board: Optional[Board] = None):
        """Initialize GameState with optional board.
        
        Args:
            board: Board object (defaults to 20x20 if not provided)
        """
        self.board = board if board else Board()
        self.snake: Optional[Snake] = None
        self.food: Optional[Position] = None
        self.score: int = 0
        self.status: Status = Status.PLAYING
        
    def initialize(self) -> None:
        """Initialize the game to starting state.
        
        Sets up:
        - Snake at center with length 3 moving right
        - Score at 0
        - Status to PLAYING
        - Food at random unoccupied position
        
        Requirements: 4.1, 4.2, 4.3, 4.4, 4.5
        """
        # Create snake at center with length 3, moving right
        center = self.board.getCenter()
        segments = [
            center,
            Position(center.x - 1, center.y),
            Position(center.x - 2, center.y)
        ]
        self.snake = Snake(segments, Direction.RIGHT)
        
        # Initialize score
        self.score = 0
        
        # Set status to playing
        self.status = Status.PLAYING
        
        # Spawn initial food
        self.spawn_food()

    
    def spawn_food(self) -> None:
        """Spawn food at a random empty position.
        
        Food will never spawn on snake segments.
        
        Requirements: 2.3, 2.4, 4.4
        """
        occupied_positions = self.snake.segments if self.snake else []
        self.food = self.board.getRandomEmptyPosition(occupied_positions)
    
    def check_collisions(self) -> bool:
        """Check if snake has collided with walls or itself.
        
        Returns:
            True if collision occurred, False otherwise
            
        Requirements: 3.1, 3.2
        """
        if not self.snake:
            return False
            
        head = self.snake.get_head()
        
        # Check wall collision
        if not self.board.isInBounds(head):
            return True
        
        # Check self-collision (head with body segments, excluding head itself)
        for i in range(1, len(self.snake.segments)):
            if head.equals(self.snake.segments[i]):
                return True
        
        return False
    
    def update(self) -> None:
        """Update game state for one tick.
        
        Handles:
        - Snake movement
        - Food consumption
        - Collision detection
        - Score updates
        
        Requirements: 1.1, 1.4, 2.1, 2.2, 2.3, 3.1, 3.2, 3.3
        """
        # Only update if game is playing
        if self.status != Status.PLAYING:
            return
        
        # Check if snake will eat food after moving
        head = self.snake.get_head()
        dx, dy = self.snake.direction.to_vector()
        next_head = Position(head.x + dx, head.y + dy)
        
        will_eat_food = next_head.equals(self.food)
        
        # Move or grow snake
        if will_eat_food:
            self.snake.grow()
            self.score += 10  # Fixed score increment
            self.spawn_food()
        else:
            self.snake.move()
        
        # Check for collisions
        if self.check_collisions():
            self.status = Status.GAME_OVER
    
    def handle_input(self, input_command) -> None:
        """Handle input commands.
        
        Args:
            input_command: Input enum value
            
        Requirements: 5.1, 5.2, 5.3, 5.4, 5.5
        """
        from ..input.input_handler import Input
        
        if input_command == Input.UP:
            self.snake.set_direction(Direction.UP)
        elif input_command == Input.DOWN:
            self.snake.set_direction(Direction.DOWN)
        elif input_command == Input.LEFT:
            self.snake.set_direction(Direction.LEFT)
        elif input_command == Input.RIGHT:
            self.snake.set_direction(Direction.RIGHT)
        elif input_command == Input.PAUSE:
            # Toggle between PLAYING and PAUSED
            if self.status == Status.PLAYING:
                self.status = Status.PAUSED
            elif self.status == Status.PAUSED:
                self.status = Status.PLAYING
        elif input_command == Input.RESTART:
            if self.status == Status.GAME_OVER:
                self.restart()
    
    def restart(self) -> None:
        """Restart the game to initial state.
        
        Requirements: 8.1, 8.2, 8.3, 8.4
        """
        self.initialize()
