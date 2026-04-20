# Requirements Document: Snake Game

## Introduction

This document specifies the requirements for a classic Snake game implementation. The game features a snake that moves around a grid-based board, eating food to grow longer while avoiding collisions with walls and itself. The player controls the snake's direction to maximize their score.

## Glossary

- **Snake**: The player-controlled entity composed of connected segments that moves continuously on the game board
- **Game_Board**: The rectangular grid area where gameplay occurs
- **Food**: An item that appears on the board which the snake can consume to grow and increase score
- **Segment**: A single unit of the snake's body
- **Head**: The front-most segment of the snake that determines collision detection
- **Direction**: One of four cardinal directions (up, down, left, right) that controls snake movement
- **Score**: A numeric value representing the player's performance, increased by eating food
- **Game_State**: The current status of the game (playing, paused, game_over)

## Requirements

### Requirement 1: Snake Movement

**User Story:** As a player, I want the snake to move continuously in the current direction, so that the game feels dynamic and challenging.

#### Acceptance Criteria

1. THE Snake SHALL move continuously in its current direction at a consistent speed
2. WHEN the player presses a direction key (up, down, left, right), THE Snake SHALL change direction on the next movement tick
3. WHEN the player presses the opposite direction to current movement, THE Snake SHALL ignore the input and continue in the current direction
4. WHILE the game is in playing state, THE Snake SHALL advance one grid cell per movement tick
5. WHEN the Snake moves, THE Head SHALL move to the new position and all other segments SHALL follow the path of the segment in front

### Requirement 2: Food Consumption and Growth

**User Story:** As a player, I want the snake to grow when it eats food, so that the game becomes progressively more challenging.

#### Acceptance Criteria

1. WHEN the Snake's head occupies the same grid cell as Food, THE Game SHALL remove the Food and increase the snake's length by one segment
2. WHEN Food is consumed, THE Score SHALL increase by a fixed amount
3. WHEN Food is consumed, THE Game SHALL spawn new Food at a random unoccupied grid cell
4. THE Game_Board SHALL have exactly one Food item present at all times during gameplay
5. WHEN the Snake grows, THE new segment SHALL be added at the tail position

### Requirement 3: Collision Detection

**User Story:** As a player, I want the game to end when the snake collides with walls or itself, so that there are clear failure conditions.

#### Acceptance Criteria

1. WHEN the Snake's head moves outside the Game_Board boundaries, THE Game SHALL transition to game_over state
2. WHEN the Snake's head occupies the same grid cell as any other segment of its body, THE Game SHALL transition to game_over state
3. WHEN the Game transitions to game_over state, THE Snake SHALL stop moving
4. WHEN the Game is in game_over state, THE Game SHALL display the final score

### Requirement 4: Game Initialization

**User Story:** As a player, I want the game to start with a clear initial state, so that each game session is fair and predictable.

#### Acceptance Criteria

1. WHEN the Game starts, THE Snake SHALL be positioned at the center of the Game_Board with an initial length of 3 segments
2. WHEN the Game starts, THE Snake SHALL be moving in a default direction (right)
3. WHEN the Game starts, THE Score SHALL be initialized to zero
4. WHEN the Game starts, THE Game SHALL spawn Food at a random unoccupied grid cell
5. WHEN the Game starts, THE Game_State SHALL be set to playing

### Requirement 5: Game Controls

**User Story:** As a player, I want intuitive keyboard controls, so that I can easily control the snake's direction.

#### Acceptance Criteria

1. WHEN the player presses the up arrow key or 'W' key, THE Snake SHALL change direction to up
2. WHEN the player presses the down arrow key or 'S' key, THE Snake SHALL change direction to down
3. WHEN the player presses the left arrow key or 'A' key, THE Snake SHALL change direction to left
4. WHEN the player presses the right arrow key or 'D' key, THE Snake SHALL change direction to right
5. WHEN the player presses the space bar, THE Game SHALL toggle between playing and paused states

### Requirement 6: Game Display

**User Story:** As a player, I want clear visual feedback, so that I can understand the game state at all times.

#### Acceptance Criteria

1. THE Game SHALL render the Game_Board as a visible grid
2. THE Game SHALL render the Snake with distinct visual styling for the head and body segments
3. THE Game SHALL render Food with distinct visual styling different from the snake
4. THE Game SHALL display the current Score prominently on the screen
5. WHEN the Game is in game_over state, THE Game SHALL display a game over message
6. WHEN the Game is in paused state, THE Game SHALL display a paused indicator

### Requirement 7: Game Board Configuration

**User Story:** As a player, I want a reasonably sized game board, so that the game is challenging but playable.

#### Acceptance Criteria

1. THE Game_Board SHALL have a width of at least 20 grid cells
2. THE Game_Board SHALL have a height of at least 20 grid cells
3. THE Game_Board SHALL have clearly defined boundaries
4. THE Game_Board SHALL use a grid-based coordinate system for positioning

### Requirement 8: Game Restart

**User Story:** As a player, I want to restart the game after game over, so that I can play multiple sessions without reloading.

#### Acceptance Criteria

1. WHEN the Game is in game_over state and the player presses the restart key (R or Enter), THE Game SHALL reset to initial state
2. WHEN the Game restarts, THE Snake SHALL return to initial position and length
3. WHEN the Game restarts, THE Score SHALL reset to zero
4. WHEN the Game restarts, THE Game_State SHALL transition to playing
