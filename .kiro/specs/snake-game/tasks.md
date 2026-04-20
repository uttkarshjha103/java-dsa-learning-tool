# Implementation Plan: Snake Game

## Overview

This implementation plan breaks down the Snake game into incremental coding tasks. The approach follows a bottom-up strategy: first implementing core data structures and models, then game logic, collision detection, and finally the game loop and rendering. Each task builds on previous work, with property-based tests integrated throughout to validate correctness early.

The implementation will use Python with pygame for rendering and Hypothesis for property-based testing.

## Tasks

- [x] 1. Set up project structure and dependencies
  - Create project directory structure (src/, tests/)
  - Set up Python virtual environment
  - Install dependencies: pygame, hypothesis, pytest
  - Create basic project configuration files
  - _Requirements: All_

- [ ] 2. Implement core data models
  - [x] 2.1 Implement Position class
    - Create Position class with x, y coordinates
    - Implement equals method for position comparison
    - Implement __hash__ and __eq__ for use in sets/dicts
    - _Requirements: 7.4_
  
  - [x] 2.2 Write property test for Position
    - **Property 12: Grid-Based Coordinates**
    - **Validates: Requirements 7.4**
  
  - [x] 2.3 Implement Direction enum
    - Create Direction enum with UP, DOWN, LEFT, RIGHT
    - Implement opposite() method to get opposite direction
    - Implement toVector() method to get (dx, dy) movement vector
    - _Requirements: 1.2, 1.3_
  
  - [x] 2.4 Write unit tests for Direction
    - Test opposite() returns correct opposite directions
    - Test toVector() returns correct movement vectors
    - _Requirements: 1.2, 1.3_

- [ ] 3. Implement Board class
  - [x] 3.1 Create Board class with width and height
    - Initialize board with configurable dimensions (default 20x20)
    - Implement isInBounds() method for boundary checking
    - Implement getCenter() method to return center position
    - Implement getRandomEmptyPosition() method
    - _Requirements: 7.1, 7.2, 7.3, 7.4_
  
  - [x] 3.2 Write unit tests for Board
    - Test board dimensions are at least 20x20
    - Test isInBounds() correctly identifies valid/invalid positions
    - Test getCenter() returns correct center position
    - _Requirements: 7.1, 7.2, 7.3_

- [ ] 4. Implement Snake class
  - [x] 4.1 Create Snake class with segments and direction
    - Initialize snake with list of Position objects (head at index 0)
    - Implement getHead(), getTail(), getLength() methods
    - Implement containsPosition() method to check if position is in snake
    - _Requirements: 1.1, 1.5_
  
  - [x] 4.2 Implement snake movement logic
    - Implement move() method that adds new head and removes tail
    - Implement grow() method that adds new head but keeps tail
    - Implement setDirection() method with opposite direction validation
    - _Requirements: 1.1, 1.2, 1.3, 1.5, 2.5_
  
  - [x] 4.3 Write property test for snake movement
    - **Property 1: Snake Movement Advances One Cell**
    - **Validates: Requirements 1.1, 1.4, 1.5**
  
  - [x] 4.4 Write property test for direction changes
    - **Property 2: Valid Direction Changes**
    - **Validates: Requirements 1.2, 5.1, 5.2, 5.3, 5.4**
  
  - [x] 4.5 Write property test for opposite direction
    - **Property 3: Opposite Direction Ignored**
    - **Validates: Requirements 1.3**

- [x] 5. Checkpoint - Ensure core models work correctly
  - Run all tests to verify Position, Direction, Board, and Snake classes
  - Ensure all tests pass, ask the user if questions arise

- [ ] 6. Implement GameState class
  - [x] 6.1 Create GameState class with all game state fields
    - Create Status enum (PLAYING, PAUSED, GAME_OVER)
    - Initialize GameState with snake, food, score, status, board
    - Implement initialize() method to set up initial game state
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_
  
  - [x] 6.2 Write unit tests for game initialization
    - Test snake starts at center with length 3
    - Test snake starts moving right
    - Test score starts at 0
    - Test initial food spawns at unoccupied position
    - Test initial status is PLAYING
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_
  
  - [x] 6.3 Implement food spawning logic
    - Implement spawnFood() method to place food at random empty position
    - Ensure food never spawns on snake segments
    - _Requirements: 2.3, 2.4, 4.4_
  
  - [x] 6.4 Write property test for food spawning
    - **Property 5: Food Respawns After Consumption**
    - **Validates: Requirements 2.3**
  
  - [x] 6.5 Write property test for food invariant
    - **Property 6: Exactly One Food Item Invariant**
    - **Validates: Requirements 2.4**

- [ ] 7. Implement collision detection
  - [x] 7.1 Implement checkCollisions() method
    - Check if snake head is out of bounds (wall collision)
    - Check if snake head overlaps with body segments (self-collision)
    - Return boolean indicating if collision occurred
    - _Requirements: 3.1, 3.2_
  
  - [x] 7.2 Write property test for wall collision
    - **Property 7: Wall Collision Ends Game**
    - **Validates: Requirements 3.1**
  
  - [x] 7.3 Write property test for self-collision
    - **Property 8: Self-Collision Ends Game**
    - **Validates: Requirements 3.2**

- [ ] 8. Implement game update logic
  - [x] 8.1 Implement update() method in GameState
    - Check if game is in PLAYING status, otherwise return early
    - Move snake in current direction
    - Check if snake head is at food position
    - If food consumed: grow snake, increase score, spawn new food
    - Check for collisions and update status to GAME_OVER if needed
    - _Requirements: 1.1, 1.4, 2.1, 2.2, 2.3, 3.1, 3.2, 3.3_
  
  - [x] 8.2 Write property test for food consumption
    - **Property 4: Food Consumption Grows Snake and Increases Score**
    - **Validates: Requirements 2.1, 2.2, 2.5**
  
  - [x] 8.3 Write property test for game over stops movement
    - **Property 9: Game Over Stops Movement**
    - **Validates: Requirements 3.3**

- [ ] 9. Implement input handling
  - [x] 9.1 Create Input enum and InputHandler class
    - Create Input enum (UP, DOWN, LEFT, RIGHT, PAUSE, RESTART, NONE)
    - Implement processKey() method to map pygame keys to Input enum
    - Map arrow keys and WASD to direction inputs
    - Map space bar to PAUSE input
    - Map R and Enter keys to RESTART input
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5_
  
  - [x] 9.2 Implement handleInput() method in GameState
    - Process direction inputs by calling snake.setDirection()
    - Process PAUSE input by toggling between PLAYING and PAUSED
    - Process RESTART input by calling restart() method
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5_
  
  - [x] 9.3 Write property test for pause toggle
    - **Property 10: Pause Toggle**
    - **Validates: Requirements 5.5**

- [ ] 10. Implement restart functionality
  - [x] 10.1 Implement restart() method in GameState
    - Reset game state to initial configuration
    - Call initialize() to set up fresh game state
    - _Requirements: 8.1, 8.2, 8.3, 8.4_
  
  - [x] 10.2 Write property test for restart
    - **Property 13: Restart Resets to Initial State**
    - **Validates: Requirements 8.1, 8.2, 8.3, 8.4**

- [x] 11. Checkpoint - Ensure game logic is complete
  - Run all tests to verify game state, collision detection, and input handling
  - Ensure all tests pass, ask the user if questions arise

- [ ] 12. Implement Renderer class
  - [x] 12.1 Create Renderer class with pygame
    - Initialize pygame and create game window
    - Set up colors for snake, food, background, grid
    - Implement renderBoard() to draw grid lines
    - _Requirements: 6.1_
  
  - [x] 12.2 Implement snake and food rendering
    - Implement renderSnake() to draw snake segments
    - Draw head with distinct color from body
    - Implement renderFood() to draw food item
    - _Requirements: 6.2, 6.3_
  
  - [x] 12.3 Implement UI rendering
    - Implement renderScore() to display current score
    - Implement renderStatus() to show game over and paused messages
    - _Requirements: 6.4, 6.5, 6.6_
  
  - [x] 12.4 Implement main render() method
    - Call all render sub-methods in correct order
    - Update pygame display
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6_
  
  - [x] 12.5 Write property test for display content
    - **Property 11: Display Contains Game State Information**
    - **Validates: Requirements 6.4, 6.5, 6.6**

- [ ] 13. Implement main Game class and game loop
  - [x] 13.1 Create Game class
    - Initialize GameState, InputHandler, and Renderer
    - Set tick rate (e.g., 10 ticks per second)
    - Implement start() method to begin game loop
    - _Requirements: All_
  
  - [x] 13.2 Implement game loop
    - Implement gameLoop() method with fixed time step
    - Process pygame events and call inputHandler.processKey()
    - Call gameState.update() at each tick
    - Call renderer.render() to draw current state
    - Handle quit events
    - _Requirements: All_
  
  - [x] 13.3 Create main entry point
    - Create main.py with game initialization
    - Instantiate Game and call start()
    - _Requirements: All_

- [ ] 14. Integration testing and polish
  - [x] 14.1 Write integration tests
    - Test complete game flow: start → move → eat food → grow → collision → game over
    - Test pause and restart functionality
    - Test multiple food consumption cycles
    - _Requirements: All_
  
  - [x] 14.2 Manual testing and adjustments
    - Run the game and verify all requirements are met
    - Adjust tick rate if game feels too fast or slow
    - Verify visual appearance meets requirements
    - _Requirements: All_

- [x] 15. Final checkpoint - Complete implementation
  - Run all tests (unit tests and property tests)
  - Play the game to verify all functionality works correctly
  - Ensure all tests pass, ask the user if questions arise

## Notes

- Each task references specific requirements for traceability
- Property-based tests should run minimum 100 iterations each
- Each property test should be tagged with: `# Feature: snake-game, Property N: [description]`
- The implementation uses Python with pygame for rendering and Hypothesis for property-based testing
- Checkpoints ensure incremental validation of functionality
- Core game logic is implemented before rendering to enable early testing

