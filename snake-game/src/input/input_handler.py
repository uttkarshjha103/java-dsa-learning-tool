"""Input handler for processing keyboard input."""

from enum import Enum
import pygame


class Input(Enum):
    """Input command enumeration."""
    UP = "UP"
    DOWN = "DOWN"
    LEFT = "LEFT"
    RIGHT = "RIGHT"
    PAUSE = "PAUSE"
    RESTART = "RESTART"
    NONE = "NONE"


class InputHandler:
    """Handles keyboard input and translates to game commands."""
    
    @staticmethod
    def process_key(key: int) -> Input:
        """Process a pygame key and return corresponding Input command.
        
        Args:
            key: pygame key code
            
        Returns:
            Input enum value
            
        Requirements: 5.1, 5.2, 5.3, 5.4, 5.5
        """
        # Arrow keys
        if key == pygame.K_UP:
            return Input.UP
        elif key == pygame.K_DOWN:
            return Input.DOWN
        elif key == pygame.K_LEFT:
            return Input.LEFT
        elif key == pygame.K_RIGHT:
            return Input.RIGHT
        
        # WASD keys
        elif key == pygame.K_w:
            return Input.UP
        elif key == pygame.K_s:
            return Input.DOWN
        elif key == pygame.K_a:
            return Input.LEFT
        elif key == pygame.K_d:
            return Input.RIGHT
        
        # Pause
        elif key == pygame.K_SPACE:
            return Input.PAUSE
        
        # Restart
        elif key == pygame.K_r or key == pygame.K_RETURN:
            return Input.RESTART
        
        else:
            return Input.NONE
