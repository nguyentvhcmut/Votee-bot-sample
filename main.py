"""
Main entry point for the Wordle Bot.
Demonstrates how to use the bot for different scenarios.
"""

import argparse
import logging
import sys
from typing import Optional

from wordle_bot import WordleBot, BotConfig
from game_logic import GameMode

# Setup basic logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


def main():
    """Main entry point for the Wordle Bot."""
    parser = argparse.ArgumentParser(description="AI Wordle Bot")
    parser.add_argument("--mode", choices=["daily", "random", "specific"], default="random",
                       help="Game mode to play")
    parser.add_argument("--word", type=str, help="Target word for specific mode")
    parser.add_argument("--seed", type=int, help="Seed for random mode")
    parser.add_argument("--games", type=int, default=1, help="Number of games to play")
    parser.add_argument("--api-url", type=str, default="http://localhost:8000",
                       help="API base URL")
    parser.add_argument("--delay", type=float, default=1.0,
                       help="Delay between guesses in seconds")
    parser.add_argument("--verbose", action="store_true", help="Verbose output")
    parser.add_argument("--benchmark", action="store_true", help="Run benchmark mode")
    parser.add_argument("--benchmark-games", type=int, default=100,
                       help="Number of games for benchmark")
    
    args = parser.parse_args()
    
    # Create bot configuration
    config = BotConfig(
        api_base_url=args.api_url,
        delay_between_guesses=args.delay,
        verbose=args.verbose
    )
    
    # Create bot instance
    bot = WordleBot(config)
    
    try:
        if args.benchmark:
            # Run benchmark
            print(f"Running benchmark with {args.benchmark_games} games...")
            benchmark_results = bot.benchmark(args.benchmark_games)
            
            print("\n" + "="*60)
            print("BENCHMARK RESULTS")
            print("="*60)
            print(f"Total Games: {benchmark_results['total_games']}")
            print(f"Won Games: {benchmark_results['won_games']}")
            print(f"Lost Games: {benchmark_results['lost_games']}")
            print(f"Win Rate: {benchmark_results['win_rate']:.1f}%")
            print(f"Average Guesses: {benchmark_results['average_guesses']:.2f}")
            print(f"Average Game Time: {benchmark_results['average_game_time']:.2f}s")
            
            print("\nGuess Distribution:")
            for guesses, count in sorted(benchmark_results['guess_distribution'].items()):
                percentage = (count / benchmark_results['total_games']) * 100
                print(f"  {guesses} guesses: {count} games ({percentage:.1f}%)")
            
            print("="*60)
            
        else:
            # Play regular games
            mode = GameMode(args.mode)
            
            if args.mode == "specific" and not args.word:
                print("Error: --word is required for specific mode")
                sys.exit(1)
            
            if args.games == 1:
                # Single game
                if mode == GameMode.DAILY:
                    result = bot.play_daily_game()
                elif mode == GameMode.RANDOM:
                    result = bot.play_random_game(args.seed)
                elif mode == GameMode.SPECIFIC:
                    result = bot.play_specific_word(args.word)
                
                print(f"\nGame Result: {'WON' if result['won'] else 'LOST'}")
                print(f"Guesses Used: {result['guesses_used']}")
                print(f"Game Time: {result['game_time']:.2f}s")
                
            else:
                # Multiple games
                kwargs = {}
                if args.seed:
                    kwargs['seed'] = args.seed
                if args.word:
                    kwargs['target_word'] = args.word
                
                results = bot.play_multiple_games(args.games, mode, **kwargs)
                
                # Print summary
                won_games = sum(1 for r in results if r.get('won', False))
                total_guesses = sum(r.get('guesses_used', 0) for r in results)
                
                print(f"\nGames Summary:")
                print(f"Won: {won_games}/{args.games} ({won_games/args.games*100:.1f}%)")
                print(f"Average Guesses: {total_guesses/args.games:.2f}")
            
            # Print statistics
            bot.print_statistics()
    
    except KeyboardInterrupt:
        print("\nBot stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"Error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
