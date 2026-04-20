# Design Document: Snake Game

## Overview

The Snake game is a classic arcade game implemented as a grid-based application where a player controls a continuously moving snake that grows by consuming food while avoiding collisions with walls and itself. The design follows a model-view-controller (MVC) pattern with clear separation between game state, rendering, and input handling.

The game operates on a fixed-rate game loop that updates the game state at regular intervals (ticks), processes player input, detects collisions, and renders the current state to the screen. The core challenge lies in maintaining consistent game state updates, accurate collision detection, and responsive controls.

## Architecture

The system is organized into the following layers:

```
┌─────────────────────────────────────┐
│         Main Game Loop              │
│  (Initialization, Update, Render)   │
└─────────────────────────────────────┘
           │
           ├──────────────┬──────────────┬──────────────┐
           ▼              ▼              ▼              ▼
    ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐
    │  Game    │   │  Input   │   │ Renderer │   │  Board   │
    │  State   │   │ Handler  │   │          │   │          │
    └──────────┘   └──────────┘   └──────────┘   └──────────┘
           │              │              │              │
           └──────────────┴──────────────┴──────────────┘
                          │
                          ▼
                   ┌──────────────┐
                   │    Snake     │
                   │    Model     │
                   └──────────────┘
```

**Game Loop**: Orchestrates the game by calling update and render methods at fixed intervals. Manages the game lifecycle (start, pause, restart).

**Game State**: Maintains the current state of the game including snake position, food location, score, and game status (playing, paused, game_over).

**Input Handler**: Processes keyboard input and translates it into game commands (direction changes, pause, restart).

**Renderer**: Responsible for drawing the game board, snake, food, score, and status messages to the screen.

**Board**: Manages the grid-based coordinate system and boundary definitions.

**Snake Model**: Represents the snake as a collection of segments with operations for movement, growth, and collision detection.

## Components and Interfaces

### Position

Represents a grid coordinate on the game board.

```
class Position:
    x: integer
    y: integer
    
    equals(other: Position) -> boolean
```

### Direction

Enumeration of possible movement directions.

```
enum Direction:
    UP, DOWN, LEFT, RIGHT
    
    opposite() -> Direction
    toVector() -> Position  // Returns (dx, dy) for this direction
```

### Snake

Represents the snake entity with its segments and movement logic.

```
class Snake:
    segments: List<Position>  // Head is at index 0
    direction: Direction
    
    getHead() -> Position
    getTail() -> Position
    move() -> void  // Moves snake one cell in current direction
    grow() -> void  // Adds segment at current tail position
    setDirection(newDir: Direction) -> void  // Changes direction if valid
    containsPosition(pos: Position) -> boolean
    getLength() -> integer
```

### Board

Manages the game board dimensions and boundary checking.

```
class Board:
    width: integer
    height: integer
    
    isInBounds(pos: Position) -> boolean
    getCenter() -> Position
    getRandomEmptyPosition(snake: Snake, food: Position) -> Position
```

### GameState

Maintains the complete game state.

```
enum Status:
    PLAYING, PAUSED, GAME_OVER

class GameState:
    snake: Snake
    food: Position
    score: integer
    status: Status
    board: Board
    
    initialize() -> void
    update() -> void  // Called each game tick
    handleInput(input: Input) -> void
    checkCollisions() -> boolean
    spawnFood() -> void
    restart() -> void
```

### InputHandler

Processes player input.

```
class InputHandler:
    processKey(key: KeyCode) -> Input
    
enum Input:
    UP, DOWN, LEFT, RIGHT, PAUSE, RESTART, NONE
```

### Renderer

Handles all visual output.

```
class Renderer:
    render(gameState: GameState) -> void
    renderBoard(board: Board) -> void
    renderSnake(snake: Snake) -> void
    renderFood(position: Position) -> void
    renderScore(score: integer) -> void
    renderStatus(status: Status) -> void
```

### Game

Main game controller that orchestrates all components.

```
class Game:
    gameState: GameState
    inputHandler: InputHandler
    renderer: Renderer
    tickRate: integer  // Milliseconds per game tick
    
    start() -> void
    gameLoop() -> void
    update() -> void
    render() -> void
    stop() -> void
```

## Data Models

### Snake Representation

The snake is represented as an ordered list of positions where:
- Index 0 is the head (front of snake)
- Index n-1 is the tail (back of snake)
- Each segment occupies exactly one grid cell

Movement is implemented by:
1. Adding a new head position in the current direction
2. Removing the tail position (unless growing)

Growth is implemented by:
1. Adding a new head position in the current direction
2. Keeping the tail position (not removing it)

### Game State Model

```
GameState {
    snake: Snake {
        segments: [(x1, y1), (x2, y2), ..., (xn, yn)]
        direction: Direction
    }
    food: (fx, fy)
    score: integer
    status: Status
    board: Board {
        width: integer
        height: integer
    }
}
```

### Coordinate System

- Origin (0, 0) is at the top-left corner
- X-axis increases to the right
- Y-axis increases downward
- All positions are integer grid coordinates
- Valid positions: 0 <= x < width, 0 <= y < height

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Based on the prework analysis and property reflection, here are the consolidated correctness properties:

### Property 1: Snake Movement Advances One Cell

*For any* game state in playing status, when the game updates (one tick), the snake's head should move exactly one grid cell in the current direction, and each body segment should occupy the previous position of the segment in front of it.

**Validates: Requirements 1.1, 1.4, 1.5**

### Property 2: Valid Direction Changes

*For any* game state and any direction input that is not opposite to the current direction, setting the direction should update the snake's direction to the new value.

**Validates: Requirements 1.2, 5.1, 5.2, 5.3, 5.4**

### Property 3: Opposite Direction Ignored

*For any* snake moving in a direction, attempting to change to the opposite direction should leave the snake's direction unchanged.

**Validates: Requirements 1.3**

### Property 4: Food Consumption Grows Snake and Increases Score

*For any* game state where the snake's head position equals the food position after a move, the snake's length should increase by one segment (added at the previous tail position), and the score should increase by a fixed amount.

**Validates: Requirements 2.1, 2.2, 2.5**

### Property 5: Food Respawns After Consumption

*For any* game state where food is consumed, the game should spawn exactly one new food item at an unoccupied grid cell (not occupied by any snake segment).

**Validates: Requirements 2.3**

### Property 6: Exactly One Food Item Invariant

*For any* game state with status playing or paused, there should be exactly one food item on the board.

**Validates: Requirements 2.4**

### Property 7: Wall Collision Ends Game

*For any* game state where the snake's head position is outside the board boundaries (x < 0 or x >= width or y < 0 or y >= height), the game status should be game_over.

**Validates: Requirements 3.1**

### Property 8: Self-Collision Ends Game

*For any* game state where the snake's head position equals any of its body segment positions (segments other than the head), the game status should be game_over.

**Validates: Requirements 3.2**

### Property 9: Game Over Stops Movement

*For any* game state with status game_over, calling update should not change the snake's position.

**Validates: Requirements 3.3**

### Property 10: Pause Toggle

*For any* game state with status playing or paused, pressing the pause input should toggle the status to the opposite state (playing ↔ paused).

**Validates: Requirements 5.5**

### Property 11: Display Contains Game State Information

*For any* game state, the rendered output should contain the current score, and when status is game_over, it should contain a game over message, and when status is paused, it should contain a paused indicator.

**Validates: Requirements 6.4, 6.5, 6.6**

### Property 12: Grid-Based Coordinates

*For any* position in the game (snake segments or food), the coordinates should be integers representing grid cells.

**Validates: Requirements 7.4**

### Property 13: Restart Resets to Initial State

*For any* game state with status game_over, calling restart should produce a game state equivalent to a newly initialized game (snake at center with length 3 moving right, score 0, status playing, one food item spawned).

**Validates: Requirements 8.1, 8.2, 8.3, 8.4**

## Error Handling

### Invalid Input Handling

- **Opposite Direction Input**: Silently ignored, snake continues in current direction
- **Input During Game Over**: Only restart input is processed, all other inputs ignored
- **Input During Pause**: Only pause toggle and restart inputs are processed

### Boundary Conditions

- **Food Spawning**: If no empty cells available (snake fills entire board), game should handle gracefully (this is a theoretical edge case for very large snakes)
- **Initial Food Spawn**: Ensure food never spawns on initial snake position

### State Validation

- **Snake Integrity**: Ensure snake segments remain connected (each segment is adjacent to the next)
- **Position Validity**: All positions should be within board bounds or trigger game over
- **Score Consistency**: Score should only increase, never decrease

## Testing Strategy

The testing strategy employs both unit tests and property-based tests to ensure comprehensive coverage:

### Unit Testing

Unit tests will focus on:
- **Initialization**: Verify initial game state matches requirements (snake at center, length 3, direction right, score 0, one food item)
- **Edge Cases**: Test boundary conditions like food spawning when board is nearly full
- **Specific Scenarios**: Test concrete examples like a 3-move sequence with food consumption
- **Integration**: Test interaction between components (e.g., input handler → game state → renderer)

### Property-Based Testing

Property-based tests will validate the 13 correctness properties defined above. We will use a property-based testing library appropriate for the implementation language (e.g., Hypothesis for Python, fast-check for TypeScript/JavaScript, QuickCheck for Haskell, JUnit-Quickcheck for Java).

**Configuration**:
- Each property test should run a minimum of 100 iterations
- Each test should be tagged with a comment: `Feature: snake-game, Property N: [property description]`
- Tests should generate random game states, directions, and positions to validate properties across diverse inputs

**Test Data Generation**:
- Random game states with varying snake lengths and positions
- Random valid and invalid direction inputs
- Random board positions for food spawning
- Edge cases: snake near boundaries, snake about to collide with itself

**Property Test Examples**:

1. **Property 1 Test**: Generate random game states in playing status, call update, verify head moved one cell in direction and body segments followed
2. **Property 6 Test**: Generate random game states, count food items, verify count equals 1
3. **Property 7 Test**: Generate game states with snake head at various boundary positions, verify game over status
4. **Property 13 Test**: Generate random game over states, call restart, verify resulting state matches initial state

### Test Coverage Goals

- All 13 correctness properties implemented as property-based tests
- Unit tests for initialization (Requirements 4.1-4.5)
- Unit tests for board configuration (Requirements 7.1-7.3)
- Integration tests for complete game flow (start → play → game over → restart)

### Testing Tools

The implementation should use:
- A property-based testing library (language-specific)
- A standard unit testing framework
- Assertion libraries for state validation
- Mock/stub capabilities for testing rendering without actual display output

