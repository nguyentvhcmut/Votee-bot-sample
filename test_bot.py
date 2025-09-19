"""
Test script for the Wordle Bot.
Tests the bot's functionality without requiring a running API server.
"""

import unittest
from unittest.mock import Mock, patch
from wordle_bot import WordleBot, BotConfig
from word_solver import WordSolver, LetterConstraints
from game_logic import GameManager, GameMode
from api_client import GuessResult, ResultKind


class TestWordSolver(unittest.TestCase):
    """Test the WordSolver class."""
    
    def setUp(self):
        self.solver = WordSolver(['slate', 'crane', 'adieu', 'house', 'mouse'])
    
    def test_initial_state(self):
        """Test initial solver state."""
        self.assertEqual(len(self.solver.guess_history), 0)
        self.assertEqual(len(self.solver.constraints.correct_letters), 0)
        self.assertEqual(len(self.solver.constraints.present_letters), 0)
        self.assertEqual(len(self.solver.constraints.absent_letters), 0)
    
    def test_update_constraints_correct(self):
        """Test updating constraints with correct letters."""
        # Mock guess results for "slate" with 's' and 'l' correct
        results = [
            GuessResult(0, 's', ResultKind.CORRECT),
            GuessResult(1, 'l', ResultKind.CORRECT),
            GuessResult(2, 'a', ResultKind.ABSENT),
            GuessResult(3, 't', ResultKind.ABSENT),
            GuessResult(4, 'e', ResultKind.ABSENT)
        ]
        
        self.solver.update_constraints(results)
        
        self.assertEqual(self.solver.constraints.correct_letters[0], 's')
        self.assertEqual(self.solver.constraints.correct_letters[1], 'l')
        self.assertIn('a', self.solver.constraints.absent_letters)
        self.assertIn('t', self.solver.constraints.absent_letters)
        self.assertIn('e', self.solver.constraints.absent_letters)
    
    def test_update_constraints_present(self):
        """Test updating constraints with present letters."""
        # Mock guess results for "crane" with 'r' present but not in position 1
        results = [
            GuessResult(0, 'c', ResultKind.ABSENT),
            GuessResult(1, 'r', ResultKind.ABSENT),
            GuessResult(2, 'a', ResultKind.PRESENT),
            GuessResult(3, 'n', ResultKind.ABSENT),
            GuessResult(4, 'e', ResultKind.ABSENT)
        ]
        
        self.solver.update_constraints(results)
        
        self.assertIn('a', self.solver.constraints.present_letters)
        self.assertIn('a', self.solver.constraints.position_exclusions[2])
    
    def test_get_valid_words(self):
        """Test getting valid words based on constraints."""
        # Set up constraints: first letter is 's', second letter is 'l'
        self.solver.constraints.correct_letters[0] = 's'
        self.solver.constraints.correct_letters[1] = 'l'
        
        valid_words = self.solver.get_valid_words()
        
        # Should only return words starting with 'sl'
        self.assertIn('slate', valid_words)
        self.assertNotIn('crane', valid_words)
        self.assertNotIn('house', valid_words)
    
    def test_calculate_word_score(self):
        """Test word scoring algorithm."""
        score = self.solver.calculate_word_score('slate')
        self.assertGreater(score, 0)
        
        # Words with unique letters should score higher
        unique_score = self.solver.calculate_word_score('adieu')
        repeated_score = self.solver.calculate_word_score('hello')  # has repeated 'l'
        self.assertGreater(unique_score, repeated_score)
    
    def test_reset(self):
        """Test resetting the solver."""
        # Add some state
        self.solver.constraints.correct_letters[0] = 's'
        self.solver.guess_history.append('slate')
        
        # Reset
        self.solver.reset()
        
        # Check state is cleared
        self.assertEqual(len(self.solver.constraints.correct_letters), 0)
        self.assertEqual(len(self.solver.guess_history), 0)


class TestGameManager(unittest.TestCase):
    """Test the GameManager class."""
    
    def setUp(self):
        self.mock_api = Mock()
        self.manager = GameManager(self.mock_api, word_length=5)
    
    def test_start_new_game(self):
        """Test starting a new game."""
        game = self.manager.start_new_game(GameMode.RANDOM)
        
        self.assertIsNotNone(game)
        self.assertEqual(game.word_length, 5)
        self.assertEqual(len(game.guesses), 0)
        self.assertEqual(self.manager.current_game, game)
    
    def test_validate_guess(self):
        """Test guess validation."""
        # Valid guess
        self.assertTrue(self.manager._validate_guess('slate'))
        
        # Invalid guesses
        self.assertFalse(self.manager._validate_guess(''))  # Empty
        self.assertFalse(self.manager._validate_guess('slat'))  # Too short
        self.assertFalse(self.manager._validate_guess('slatee'))  # Too long
        self.assertFalse(self.manager._validate_guess('slat1'))  # Non-alphabetic
    
    def test_game_summary(self):
        """Test getting game summary."""
        # Start a game
        self.manager.start_new_game(GameMode.RANDOM)
        
        # Mock some guesses
        mock_results = [
            GuessResult(0, 's', ResultKind.CORRECT),
            GuessResult(1, 'l', ResultKind.CORRECT),
            GuessResult(2, 'a', ResultKind.CORRECT),
            GuessResult(3, 't', ResultKind.CORRECT),
            GuessResult(4, 'e', ResultKind.CORRECT)
        ]
        self.manager.current_game.add_guess(mock_results)
        
        summary = self.manager.get_game_summary()
        
        self.assertEqual(summary['status'], 'won')
        self.assertEqual(summary['guesses_made'], 1)
        self.assertEqual(summary['word_length'], 5)


class TestWordleBot(unittest.TestCase):
    """Test the WordleBot class."""
    
    def setUp(self):
        self.config = BotConfig(
            api_base_url="http://test.com",
            delay_between_guesses=0,
            verbose=False
        )
    
    @patch('wordle_bot.PuzzleAPIClient')
    def test_bot_initialization(self, mock_api_client):
        """Test bot initialization."""
        bot = WordleBot(self.config)
        
        self.assertIsNotNone(bot.api_client)
        self.assertIsNotNone(bot.word_solver)
        self.assertIsNotNone(bot.game_manager)
        self.assertEqual(bot.config, self.config)
    
    @patch('wordle_bot.PuzzleAPIClient')
    def test_play_random_game_mock(self, mock_api_client):
        """Test playing a random game with mocked API."""
        # Setup mock API responses
        mock_client_instance = mock_api_client.return_value
        mock_client_instance.guess_random.side_effect = [
            # First guess: 'slate' with some correct letters
            [
                GuessResult(0, 's', ResultKind.CORRECT),
                GuessResult(1, 'l', ResultKind.ABSENT),
                GuessResult(2, 'a', ResultKind.ABSENT),
                GuessResult(3, 't', ResultKind.ABSENT),
                GuessResult(4, 'e', ResultKind.ABSENT)
            ],
            # Second guess: 'sword' - win
            [
                GuessResult(0, 's', ResultKind.CORRECT),
                GuessResult(1, 'w', ResultKind.CORRECT),
                GuessResult(2, 'o', ResultKind.CORRECT),
                GuessResult(3, 'r', ResultKind.CORRECT),
                GuessResult(4, 'd', ResultKind.CORRECT)
            ]
        ]
        
        bot = WordleBot(self.config)
        result = bot.play_random_game()
        
        # Verify the game was won
        self.assertTrue(result['won'])
        self.assertEqual(result['guesses_used'], 2)
        self.assertEqual(result['mode'], 'random')
        
        # Verify API was called correctly
        self.assertEqual(mock_client_instance.guess_random.call_count, 2)


def run_tests():
    """Run all tests."""
    print("Running Wordle Bot Tests...")
    print("=" * 50)
    
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.TestLoader().loadTestsFromTestCase(TestWordSolver))
    test_suite.addTest(unittest.TestLoader().loadTestsFromTestCase(TestGameManager))
    test_suite.addTest(unittest.TestLoader().loadTestsFromTestCase(TestWordleBot))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print("\n" + "=" * 50)
    print("Test Summary:")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    
    if result.failures:
        print("\nFailures:")
        for test, traceback in result.failures:
            print(f"  {test}: {traceback}")
    
    if result.errors:
        print("\nErrors:")
        for test, traceback in result.errors:
            print(f"  {test}: {traceback}")
    
    success = len(result.failures) == 0 and len(result.errors) == 0
    print(f"\nOverall: {'PASSED' if success else 'FAILED'}")
    
    return success


if __name__ == "__main__":
    run_tests()
