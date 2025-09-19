"""
Game logic for managing Wordle-like puzzle games.
Handles game state, validation, and game flow.
"""

import logging
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum

from api_client import GameState, GuessResult, ResultKind, PuzzleAPIClient

logger = logging.getLogger(__name__)


class GameMode(Enum):
    """Enumeration for different game modes."""
    DAILY = "daily"
    RANDOM = "random"
    SPECIFIC = "specific"


@dataclass
class GameStats:
    """Statistics for a game session."""
    games_played: int = 0
    games_won: int = 0
    total_guesses: int = 0
    guess_distribution: Dict[int, int] = None  # guesses -> count
    
    def __post_init__(self):
        if self.guess_distribution is None:
            self.guess_distribution = {}
    
    def add_game(self, won: bool, guesses_used: int):
        """Add a completed game to statistics."""
        self.games_played += 1
        if won:
            self.games_won += 1
        self.total_guesses += guesses_used
        self.guess_distribution[guesses_used] = self.guess_distribution.get(guesses_used, 0) + 1
    
    def get_win_rate(self) -> float:
        """Get the win rate as a percentage."""
        if self.games_played == 0:
            return 0.0
        return (self.games_won / self.games_played) * 100
    
    def get_average_guesses(self) -> float:
        """Get the average number of guesses per game."""
        if self.games_played == 0:
            return 0.0
        return self.total_guesses / self.games_played


class GameManager:
    """Manages the game flow and state for Wordle-like puzzles."""
    
    def __init__(self, api_client: PuzzleAPIClient, word_length: int = 5):
        self.api_client = api_client
        self.word_length = word_length
        self.current_game: Optional[GameState] = None
        self.stats = GameStats()
    
    def start_new_game(self, mode: GameMode, target_word: Optional[str] = None, seed: Optional[int] = None) -> GameState:
        """Start a new game in the specified mode."""
        self.current_game = GameState(
            guesses=[],
            word_length=self.word_length,
            max_guesses=6
        )
        
        logger.info(f"Started new {mode.value} game")
        if target_word:
            logger.info(f"Target word: {target_word}")
        if seed:
            logger.info(f"Using seed: {seed}")
        
        return self.current_game
    
    def make_guess(self, guess: str, mode: GameMode, target_word: Optional[str] = None, seed: Optional[int] = None) -> List[GuessResult]:
        """Make a guess and return the results."""
        if not self.current_game:
            raise ValueError("No active game. Start a new game first.")
        
        if self.current_game.is_game_over():
            raise ValueError("Game is already over.")
        
        # Validate guess
        if not self._validate_guess(guess):
            raise ValueError(f"Invalid guess: {guess}")
        
        # Make API call based on mode
        try:
            if mode == GameMode.DAILY:
                results = self.api_client.guess_daily(guess, self.word_length)
            elif mode == GameMode.RANDOM:
                results = self.api_client.guess_random(guess, self.word_length, seed)
            elif mode == GameMode.SPECIFIC:
                if not target_word:
                    raise ValueError("Target word required for specific mode")
                results = self.api_client.guess_word(target_word, guess)
            else:
                raise ValueError(f"Unknown game mode: {mode}")
            
            # Add results to game state
            self.current_game.add_guess(results)
            
            logger.info(f"Guess '{guess}' results: {[r.result.value for r in results]}")
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to make guess: {e}")
            raise
    
    def _validate_guess(self, guess: str) -> bool:
        """Validate that a guess is properly formatted."""
        if not guess:
            return False
        
        if len(guess) != self.word_length:
            return False
        
        if not guess.isalpha():
            return False
        
        return True
    
    def is_game_over(self) -> bool:
        """Check if the current game is over."""
        return self.current_game is not None and self.current_game.is_game_over()
    
    def is_won(self) -> bool:
        """Check if the current game was won."""
        return self.current_game is not None and self.current_game.is_won()
    
    def get_game_summary(self) -> Dict[str, Any]:
        """Get a summary of the current game."""
        if not self.current_game:
            return {"status": "no_active_game"}
        
        return {
            "status": "won" if self.is_won() else "lost" if self.is_game_over() else "in_progress",
            "guesses_made": len(self.current_game.guesses),
            "max_guesses": self.current_game.max_guesses,
            "word_length": self.current_game.word_length,
            "guess_history": [
                ''.join(result.guess for result in guess)
                for guess in self.current_game.guesses
            ]
        }
    
    def finish_game(self):
        """Finish the current game and update statistics."""
        if not self.current_game:
            return
        
        won = self.is_won()
        guesses_used = len(self.current_game.guesses)
        
        self.stats.add_game(won, guesses_used)
        
        logger.info(f"Game finished: {'WON' if won else 'LOST'} in {guesses_used} guesses")
        logger.info(f"Overall stats: {self.stats.games_won}/{self.stats.games_played} games won ({self.stats.get_win_rate():.1f}%)")
        
        self.current_game = None
    
    def get_stats(self) -> GameStats:
        """Get current game statistics."""
        return self.stats
