# Snake Game

A classic Snake game implementation in Python using pygame with comprehensive property-based testing.

## Features

- Classic snake gameplay with smooth controls
- Grid-based movement system (20x20 board)
- Score tracking
- Pause functionality
- Game over and restart
- Comprehensive test suite with 88 tests including 13 property-based tests

## Setup

1. Navigate to the snake-game directory:
```bash
cd snake-game
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

Or activate the virtual environment (if already set up):
```bash
# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

Note: This project uses pygame-ce (pygame community edition) which has better support for newer Python versions.

## Run

```bash
python main.py
```

## Test

Run all tests:
```bash
pytest tests/ -v
```

Run specific test categories:
```bash
# Property-based tests only
pytest tests/ -k "property" -v

# Unit tests only
pytest tests/ -k "not property" -v
```

All 88 tests pass successfully!

## Controls

- **Arrow keys** or **WASD**: Change snake direction
  - Up Arrow / W: Move up
  - Down Arrow / S: Move down  
  - Left Arrow / A: Move left
  - Right Arrow / D: Move right
- **Space**: Pause/Resume
- **R** or **Enter**: Restart after game over

## Rules

- Eat the red food to grow and increase your score (+10 points per food)
- Avoid hitting the walls (game over)
- Avoid hitting your own body (game over)
- The game gets progressively harder as your snake grows

## Project Structure

```
snake-game/
├── src/
│   ├── models/          # Core data models
│   │   ├── position.py  # Grid position
│   │   ├── direction.py # Movement directions
│   │   ├── board.py     # Game board
│   │   └── snake.py     # Snake entity
│   ├── game/            # Game logic
│   │   ├── game_state.py # Game state management
│   │   └── game.py       # Main game loop
│   ├── input/           # Input handling
│   │   └── input_handler.py
│   └── renderer/        # Rendering
│       └── renderer.py
├── tests/               # Test suite (88 tests)
│   ├── test_position.py
│   ├── test_direction.py
│   ├── test_board.py
│   ├── test_snake.py
│   └── test_game_state.py
├── main.py             # Entry point
└── requirements.txt    # Dependencies
```

## Development

This project follows a spec-driven development approach with:
- **Requirements document**: Defines all game behaviors and acceptance criteria
- **Design document**: Architecture and 13 correctness properties
- **Property-based testing**: Using Hypothesis to validate properties across random inputs
- **88 tests total**: Unit tests + property-based tests with 100% pass rate

### Correctness Properties Tested

1. Snake Movement Advances One Cell
2. Valid Direction Changes
3. Opposite Direction Ignored
4. Food Consumption Grows Snake and Increases Score
5. Food Respawns After Consumption
6. Exactly One Food Item Invariant
7. Wall Collision Ends Game
8. Self-Collision Ends Game
9. Game Over Stops Movement
10. Pause Toggle
11. Display Contains Game State Information
12. Grid-Based Coordinates
13. Restart Resets to Initial State
