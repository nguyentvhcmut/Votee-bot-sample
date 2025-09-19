"""
Example usage of the Wordle Bot.
Demonstrates different ways to use the bot programmatically.
"""

import logging
from wordle_bot import WordleBot, BotConfig
from game_logic import GameMode

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')


def example_single_game():
    """Example: Play a single random game."""
    print("=" * 50)
    print("EXAMPLE 1: Single Random Game")
    print("=" * 50)
    
    # Create bot with default configuration
    bot = WordleBot()
    
    # Play a single random game
    result = bot.play_random_game()
    
    print(f"Game Result: {'WON' if result['won'] else 'LOST'}")
    print(f"Guesses Used: {result['guesses_used']}")
    print(f"Game Time: {result['game_time']:.2f} seconds")
    print(f"Mode: {result['mode']}")
    
    # Print game summary
    summary = result['game_summary']
    print(f"Guess History: {summary['guess_history']}")


def example_specific_word():
    """Example: Play against a specific word."""
    print("\n" + "=" * 50)
    print("EXAMPLE 2: Specific Word Challenge")
    print("=" * 50)
    
    # Create bot with custom configuration
    config = BotConfig(
        delay_between_guesses=0.5,  # Faster gameplay
        verbose=True
    )
    bot = WordleBot(config)
    
    # Play against a specific word
    target_word = "slate"
    result = bot.play_specific_word(target_word)
    
    print(f"Target Word: {target_word}")
    print(f"Game Result: {'WON' if result['won'] else 'LOST'}")
    print(f"Guesses Used: {result['guesses_used']}")
    print(f"Game Time: {result['game_time']:.2f} seconds")


def example_multiple_games():
    """Example: Play multiple games and analyze results."""
    print("\n" + "=" * 50)
    print("EXAMPLE 3: Multiple Games Analysis")
    print("=" * 50)
    
    # Create bot
    bot = WordleBot()
    
    # Play 5 random games
    num_games = 5
    results = bot.play_multiple_games(num_games, GameMode.RANDOM)
    
    # Analyze results
    won_games = [r for r in results if r.get('won', False)]
    lost_games = [r for r in results if not r.get('won', False)]
    
    print(f"Played {num_games} games:")
    print(f"Won: {len(won_games)}")
    print(f"Lost: {len(lost_games)}")
    print(f"Win Rate: {len(won_games)/num_games*100:.1f}%")
    
    if won_games:
        avg_guesses_won = sum(r['guesses_used'] for r in won_games) / len(won_games)
        print(f"Average guesses (won games): {avg_guesses_won:.2f}")
    
    # Print individual results
    print("\nIndividual Results:")
    for i, result in enumerate(results, 1):
        status = "WON" if result.get('won', False) else "LOST"
        guesses = result.get('guesses_used', 0)
        print(f"  Game {i}: {status} in {guesses} guesses")


def example_benchmark():
    """Example: Run a benchmark test."""
    print("\n" + "=" * 50)
    print("EXAMPLE 4: Benchmark Test")
    print("=" * 50)
    
    # Create bot with fast configuration for benchmarking
    config = BotConfig(
        delay_between_guesses=0.1,  # Very fast for benchmarking
        verbose=False  # Less verbose for cleaner output
    )
    bot = WordleBot(config)
    
    # Run benchmark with 20 games (smaller for demo)
    print("Running benchmark with 20 games...")
    benchmark_results = bot.benchmark(20)
    
    print(f"\nBenchmark Results:")
    print(f"Total Games: {benchmark_results['total_games']}")
    print(f"Won Games: {benchmark_results['won_games']}")
    print(f"Win Rate: {benchmark_results['win_rate']:.1f}%")
    print(f"Average Guesses: {benchmark_results['average_guesses']:.2f}")
    print(f"Average Game Time: {benchmark_results['average_game_time']:.2f}s")
    
    print("\nGuess Distribution:")
    for guesses, count in sorted(benchmark_results['guess_distribution'].items()):
        percentage = (count / benchmark_results['total_games']) * 100
        print(f"  {guesses} guesses: {count} games ({percentage:.1f}%)")


def example_custom_configuration():
    """Example: Using custom configuration and word list."""
    print("\n" + "=" * 50)
    print("EXAMPLE 5: Custom Configuration")
    print("=" * 50)
    
    # Custom word list (shorter for demo)
    custom_words = [
        'slate', 'crane', 'adieu', 'audio', 'raise', 'arise', 'irate',
        'house', 'mouse', 'horse', 'world', 'words', 'works', 'worth'
    ]
    
    # Custom configuration
    config = BotConfig(
        api_base_url="http://localhost:8000",
        word_length=5,
        delay_between_guesses=0.2,
        verbose=True,
        custom_word_list=custom_words
    )
    
    bot = WordleBot(config)
    
    # Play a game with custom settings
    result = bot.play_random_game()
    
    print(f"Custom Configuration Game:")
    print(f"Result: {'WON' if result['won'] else 'LOST'}")
    print(f"Guesses: {result['guesses_used']}")
    print(f"Time: {result['game_time']:.2f}s")


def example_statistics_tracking():
    """Example: Track statistics across multiple games."""
    print("\n" + "=" * 50)
    print("EXAMPLE 6: Statistics Tracking")
    print("=" * 50)
    
    bot = WordleBot()
    
    # Play several games
    print("Playing 3 games to demonstrate statistics...")
    
    # Game 1
    result1 = bot.play_random_game()
    print(f"Game 1: {'WON' if result1['won'] else 'LOST'} in {result1['guesses_used']} guesses")
    
    # Game 2
    result2 = bot.play_random_game()
    print(f"Game 2: {'WON' if result2['won'] else 'LOST'} in {result2['guesses_used']} guesses")
    
    # Game 3
    result3 = bot.play_random_game()
    print(f"Game 3: {'WON' if result3['won'] else 'LOST'} in {result3['guesses_used']} guesses")
    
    # Print cumulative statistics
    print("\nCumulative Statistics:")
    bot.print_statistics()


def main():
    """Run all examples."""
    print("Wordle Bot Examples")
    print("==================")
    print("Note: These examples assume the API server is running on localhost:8000")
    print("If the server is not running, the examples will fail with connection errors.")
    print()
    
    try:
        # Run examples
        example_single_game()
        example_specific_word()
        example_multiple_games()
        example_benchmark()
        example_custom_configuration()
        example_statistics_tracking()
        
        print("\n" + "=" * 50)
        print("All examples completed successfully!")
        print("=" * 50)
        
    except Exception as e:
        print(f"\nError running examples: {e}")
        print("Make sure the API server is running on localhost:8000")


if __name__ == "__main__":
    main()
