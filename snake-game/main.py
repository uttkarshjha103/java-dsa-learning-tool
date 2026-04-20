"""Main entry point for the Snake game."""

from src.game.game import Game


def main():
    """Initialize and start the game."""
    game = Game()
    game.start()


if __name__ == "__main__":
    main()
