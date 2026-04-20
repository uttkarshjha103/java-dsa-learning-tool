"""Main Game class that orchestrates the game loop."""

import pygame
from .game_state import GameState
from ..input.input_handler import InputHandler, Input
from ..renderer.renderer import Renderer
from ..models.board import Board


class Game:
    """Main game controller that orchestrates all components.
    
    Attributes:
        game_state: GameState object
        input_handler: InputHandler object
        renderer: Renderer object
        tick_rate: Milliseconds per game tick
        clock: Pygame clock for timing
    """
    
    def __init__(self, board: Board = None, tick_rate: int = 100):
        """Initialize the Game.
        
        Args:
            board: Board object (defaults to 20x20)
            tick_rate: Milliseconds per game tick (default 100ms = 10 ticks/sec)
        """
        self.board = board if board else Board()
        self.game_state = GameState(self.board)
        self.input_handler = InputHandler()
        self.renderer = Renderer(self.board)
        self.tick_rate = tick_rate
        self.clock = pygame.time.Clock()
        self.running = False
    
    def start(self) -> None:
        """Start the game and enter the game loop.
        
        Requirements: All
        """
        self.game_state.initialize()
        self.running = True
        self.game_loop()
    
    def game_loop(self) -> None:
        """Main game loop with fixed time step.
        
        Processes events, updates game state, and renders at each tick.
        
        Requirements: All
        """
        last_update = pygame.time.get_ticks()
        
        while self.running:
            current_time = pygame.time.get_ticks()
            
            # Process events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    input_command = self.input_handler.process_key(event.key)
                    self.game_state.handle_input(input_command)
            
            # Update game state at fixed tick rate
            if current_time - last_update >= self.tick_rate:
                self.game_state.update()
                last_update = current_time
            
            # Render
            self.renderer.render(self.game_state)
            
            # Control frame rate
            self.clock.tick(60)  # 60 FPS for smooth rendering
        
        pygame.quit()
    
    def stop(self) -> None:
        """Stop the game loop.
        
        Requirements: All
        """
        self.running = False
