"""Renderer class for drawing the game using pygame."""

import pygame
from ..game.game_state import GameState, Status
from ..models.board import Board


class Renderer:
    """Handles all visual rendering using pygame.
    
    Attributes:
        cell_size: Size of each grid cell in pixels
        screen: Pygame display surface
        colors: Dictionary of color definitions
    """
    
    def __init__(self, board: Board, cell_size: int = 30):
        """Initialize the renderer.
        
        Args:
            board: Board object to determine window size
            cell_size: Size of each grid cell in pixels (default 30)
        """
        self.board = board
        self.cell_size = cell_size
        self.width = board.width * cell_size
        self.height = board.height * cell_size + 50  # Extra space for score
        
        # Initialize pygame
        pygame.init()
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Snake Game")
        
        # Define colors
        self.colors = {
            'background': (20, 20, 20),
            'grid': (40, 40, 40),
            'snake_head': (0, 255, 0),
            'snake_body': (0, 200, 0),
            'food': (255, 0, 0),
            'text': (255, 255, 255),
            'game_over': (255, 100, 100)
        }
        
        # Font for text
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
    
    def render_board(self) -> None:
        """Render the game board with grid lines.
        
        Requirements: 6.1
        """
        # Fill background
        self.screen.fill(self.colors['background'])
        
        # Draw grid lines
        for x in range(0, self.width, self.cell_size):
            pygame.draw.line(self.screen, self.colors['grid'], 
                           (x, 0), (x, self.board.height * self.cell_size))
        
        for y in range(0, self.board.height * self.cell_size, self.cell_size):
            pygame.draw.line(self.screen, self.colors['grid'], 
                           (0, y), (self.width, y))
    
    def render_snake(self, game_state: GameState) -> None:
        """Render the snake.
        
        Args:
            game_state: Current game state
            
        Requirements: 6.2
        """
        if not game_state.snake:
            return
        
        for i, segment in enumerate(game_state.snake.segments):
            # Head is different color
            color = self.colors['snake_head'] if i == 0 else self.colors['snake_body']
            
            rect = pygame.Rect(
                segment.x * self.cell_size,
                segment.y * self.cell_size,
                self.cell_size,
                self.cell_size
            )
            pygame.draw.rect(self.screen, color, rect)
            pygame.draw.rect(self.screen, self.colors['background'], rect, 1)
    
    def render_food(self, game_state: GameState) -> None:
        """Render the food item.
        
        Args:
            game_state: Current game state
            
        Requirements: 6.3
        """
        if not game_state.food:
            return
        
        rect = pygame.Rect(
            game_state.food.x * self.cell_size,
            game_state.food.y * self.cell_size,
            self.cell_size,
            self.cell_size
        )
        pygame.draw.circle(self.screen, self.colors['food'], rect.center, self.cell_size // 2)
    
    def render_score(self, game_state: GameState) -> None:
        """Render the current score.
        
        Args:
            game_state: Current game state
            
        Requirements: 6.4
        """
        score_text = self.font.render(f"Score: {game_state.score}", True, self.colors['text'])
        self.screen.blit(score_text, (10, self.board.height * self.cell_size + 10))
    
    def render_status(self, game_state: GameState) -> None:
        """Render game status messages (game over, paused).
        
        Args:
            game_state: Current game state
            
        Requirements: 6.5, 6.6
        """
        if game_state.status == Status.GAME_OVER:
            # Game over message
            game_over_text = self.font.render("GAME OVER", True, self.colors['game_over'])
            restart_text = self.small_font.render("Press R or Enter to restart", True, self.colors['text'])
            
            # Center the text
            game_over_rect = game_over_text.get_rect(center=(self.width // 2, self.height // 2 - 20))
            restart_rect = restart_text.get_rect(center=(self.width // 2, self.height // 2 + 20))
            
            self.screen.blit(game_over_text, game_over_rect)
            self.screen.blit(restart_text, restart_rect)
        
        elif game_state.status == Status.PAUSED:
            # Paused message
            paused_text = self.font.render("PAUSED", True, self.colors['text'])
            resume_text = self.small_font.render("Press Space to resume", True, self.colors['text'])
            
            # Center the text
            paused_rect = paused_text.get_rect(center=(self.width // 2, self.height // 2 - 20))
            resume_rect = resume_text.get_rect(center=(self.width // 2, self.height // 2 + 20))
            
            self.screen.blit(paused_text, paused_rect)
            self.screen.blit(resume_text, resume_rect)
    
    def render(self, game_state: GameState) -> None:
        """Main render method that calls all sub-render methods.
        
        Args:
            game_state: Current game state
            
        Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6
        """
        self.render_board()
        self.render_snake(game_state)
        self.render_food(game_state)
        self.render_score(game_state)
        self.render_status(game_state)
        
        # Update display
        pygame.display.flip()
