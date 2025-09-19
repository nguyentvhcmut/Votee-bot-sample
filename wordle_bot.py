"""
Main Wordle Bot class that orchestrates the game playing.
Combines the API client, word solver, and game logic.
"""

import logging
import time
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

from api_client import PuzzleAPIClient, GameState
from word_solver import WordSolver
from game_logic import GameManager, GameMode, GameStats

logger = logging.getLogger(__name__)


@dataclass
class BotConfig:
    """Configuration for the Wordle bot."""
    api_base_url: str = "http://localhost:8000"
    word_length: int = 5
    max_guesses: int = 6
    delay_between_guesses: float = 1.0  # seconds
    verbose: bool = True
    custom_word_list: Optional[List[str]] = None


class WordleBot:
    """Main bot class that plays Wordle-like puzzles automatically."""
    
    def __init__(self, config: Optional[BotConfig] = None):
        self.config = config or BotConfig()
        
        # Initialize components
        self.api_client = PuzzleAPIClient(self.config.api_base_url)
        self.word_solver = WordSolver(self.config.custom_word_list)
        self.game_manager = GameManager(self.api_client, self.config.word_length)
        
        # Setup logging
        self._setup_logging()
        
        logger.info(f"WordleBot initialized with config: {self.config}")
    
    def _setup_logging(self):
        """Setup logging configuration."""
        level = logging.INFO if self.config.verbose else logging.WARNING
        
        logging.basicConfig(
            level=level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    
    def play_daily_game(self) -> Dict[str, Any]:
        """Play a single daily puzzle game."""
        logger.info("Starting daily game...")
        
        # Start new game
        self.game_manager.start_new_game(GameMode.DAILY)
        self.word_solver.reset()
        
        return self._play_game(GameMode.DAILY)
    
    def play_random_game(self, seed: Optional[int] = None) -> Dict[str, Any]:
        """Play a single random puzzle game."""
        logger.info(f"Starting random game (seed: {seed})...")
        
        # Start new game
        self.game_manager.start_new_game(GameMode.RANDOM, seed=seed)
        self.word_solver.reset()
        
        return self._play_game(GameMode.RANDOM, seed=seed)
    
    def play_specific_word(self, target_word: str) -> Dict[str, Any]:
        """Play against a specific word."""
        logger.info(f"Starting game against specific word: {target_word}")
        
        # Start new game
        self.game_manager.start_new_game(GameMode.SPECIFIC, target_word=target_word)
        self.word_solver.reset()
        
        return self._play_game(GameMode.SPECIFIC, target_word=target_word)
    
    def _play_game(self, mode: GameMode, target_word: Optional[str] = None, seed: Optional[int] = None) -> Dict[str, Any]:
        """Play a complete game with the given mode and parameters."""
        game_start_time = time.time()
        
        try:
            while not self.game_manager.is_game_over():
                # Get the best guess from the solver
                guess = self.word_solver.get_best_guess()
                
                if not guess:
                    logger.error("No valid guess available!")
                    break
                
                logger.info(f"Making guess: {guess}")
                
                # Make the guess
                results = self.game_manager.make_guess(guess, mode, target_word, seed)
                
                # Update the solver with the results
                self.word_solver.update_constraints(results)
                
                # Add delay between guesses if configured
                if self.config.delay_between_guesses > 0:
                    time.sleep(self.config.delay_between_guesses)
            
            # Game finished
            game_time = time.time() - game_start_time
            won = self.game_manager.is_won()
            guesses_used = len(self.game_manager.current_game.guesses) if self.game_manager.current_game else 0
            
            result = {
                "won": won,
                "guesses_used": guesses_used,
                "game_time": game_time,
                "mode": mode.value,
                "target_word": target_word,
                "seed": seed,
                "game_summary": self.game_manager.get_game_summary()
            }
            
            logger.info(f"Game completed: {'WON' if won else 'LOST'} in {guesses_used} guesses ({game_time:.2f}s)")
            
            # Update statistics
            self.game_manager.finish_game()
            
            return result
            
        except Exception as e:
            logger.error(f"Error during game: {e}")
            self.game_manager.finish_game()
            raise
    
    def play_multiple_games(self, num_games: int, mode: GameMode, **kwargs) -> List[Dict[str, Any]]:
        """Play multiple games and return results."""
        logger.info(f"Playing {num_games} {mode.value} games...")
        
        results = []
        
        for i in range(num_games):
            logger.info(f"Starting game {i+1}/{num_games}")
            
            try:
                if mode == GameMode.DAILY:
                    result = self.play_daily_game()
                elif mode == GameMode.RANDOM:
                    result = self.play_random_game(kwargs.get('seed'))
                elif mode == GameMode.SPECIFIC:
                    result = self.play_specific_word(kwargs.get('target_word'))
                else:
                    raise ValueError(f"Unsupported mode: {mode}")
                
                results.append(result)
                
                # Print progress
                if self.config.verbose:
                    print(f"Game {i+1}: {'WON' if result['won'] else 'LOST'} in {result['guesses_used']} guesses")
                
            except Exception as e:
                logger.error(f"Game {i+1} failed: {e}")
                results.append({
                    "won": False,
                    "guesses_used": 0,
                    "error": str(e),
                    "mode": mode.value
                })
        
        return results
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get comprehensive statistics about games played."""
        stats = self.game_manager.get_stats()
        
        return {
            "games_played": stats.games_played,
            "games_won": stats.games_won,
            "win_rate": stats.get_win_rate(),
            "average_guesses": stats.get_average_guesses(),
            "guess_distribution": stats.guess_distribution,
            "total_guesses": stats.total_guesses
        }
    
    def print_statistics(self):
        """Print formatted statistics."""
        stats = self.get_statistics()
        
        print("\n" + "="*50)
        print("WORDLE BOT STATISTICS")
        print("="*50)
        print(f"Games Played: {stats['games_played']}")
        print(f"Games Won: {stats['games_won']}")
        print(f"Win Rate: {stats['win_rate']:.1f}%")
        print(f"Average Guesses: {stats['average_guesses']:.2f}")
        print(f"Total Guesses: {stats['total_guesses']}")
        
        if stats['guess_distribution']:
            print("\nGuess Distribution:")
            for guesses, count in sorted(stats['guess_distribution'].items()):
                percentage = (count / stats['games_played']) * 100
                print(f"  {guesses} guesses: {count} games ({percentage:.1f}%)")
        
        print("="*50)
    
    def benchmark(self, num_games: int = 100) -> Dict[str, Any]:
        """Run a benchmark with multiple random games."""
        logger.info(f"Starting benchmark with {num_games} random games...")
        
        results = self.play_multiple_games(num_games, GameMode.RANDOM)
        
        # Calculate benchmark statistics
        won_games = [r for r in results if r.get('won', False)]
        lost_games = [r for r in results if not r.get('won', False)]
        
        benchmark_stats = {
            "total_games": len(results),
            "won_games": len(won_games),
            "lost_games": len(lost_games),
            "win_rate": (len(won_games) / len(results)) * 100 if results else 0,
            "average_guesses": sum(r.get('guesses_used', 0) for r in results) / len(results) if results else 0,
            "average_game_time": sum(r.get('game_time', 0) for r in results) / len(results) if results else 0,
            "guess_distribution": {}
        }
        
        # Calculate guess distribution
        for result in results:
            guesses = result.get('guesses_used', 0)
            benchmark_stats['guess_distribution'][guesses] = benchmark_stats['guess_distribution'].get(guesses, 0) + 1
        
        logger.info(f"Benchmark completed: {benchmark_stats['win_rate']:.1f}% win rate")
        
        return benchmark_stats
