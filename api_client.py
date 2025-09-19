"""
API Client for Wordle-like puzzle game.
Handles all communication with the puzzle API.
"""

import requests
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ResultKind(Enum):
    """Enumeration for guess result types."""
    ABSENT = "absent"
    PRESENT = "present"
    CORRECT = "correct"


@dataclass
class GuessResult:
    """Represents the result of a single letter guess."""
    slot: int
    guess: str
    result: ResultKind
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'GuessResult':
        """Create GuessResult from API response dictionary."""
        return cls(
            slot=data['slot'],
            guess=data['guess'],
            result=ResultKind(data['result'])
        )


@dataclass
class GameState:
    """Represents the current state of a game."""
    guesses: List[List[GuessResult]]
    word_length: int
    max_guesses: int = 6
    
    def __post_init__(self):
        if not hasattr(self, 'guesses') or self.guesses is None:
            self.guesses = []
    
    def add_guess(self, guess_results: List[GuessResult]):
        """Add a new guess to the game state."""
        self.guesses.append(guess_results)
    
    def is_game_over(self) -> bool:
        """Check if the game is over (won or lost)."""
        if not self.guesses:
            return False
        
        # Check if last guess was all correct
        last_guess = self.guesses[-1]
        if all(result.result == ResultKind.CORRECT for result in last_guess):
            return True
        
        # Check if we've reached max guesses
        return len(self.guesses) >= self.max_guesses
    
    def is_won(self) -> bool:
        """Check if the game was won."""
        if not self.guesses:
            return False
        last_guess = self.guesses[-1]
        return all(result.result == ResultKind.CORRECT for result in last_guess)


class PuzzleAPIClient:
    """Client for interacting with the Wordle-like puzzle API."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })
    
    def _make_request(self, endpoint: str, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Make a request to the API and return the response."""
        url = f"{self.base_url}{endpoint}"
        
        try:
            logger.info(f"Making request to {url} with params: {params}")
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"API response: {result}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {e}")
            raise
    
    def guess_daily(self, guess: str, size: int = 5) -> List[GuessResult]:
        """Make a guess against the daily puzzle."""
        params = {"guess": guess, "size": size}
        response = self._make_request("/daily", params)
        return [GuessResult.from_dict(item) for item in response]
    
    def guess_random(self, guess: str, size: int = 5, seed: Optional[int] = None) -> List[GuessResult]:
        """Make a guess against a random word."""
        params = {"guess": guess, "size": size}
        if seed is not None:
            params["seed"] = seed
        
        response = self._make_request("/random", params)
        return [GuessResult.from_dict(item) for item in response]
    
    def guess_word(self, word: str, guess: str) -> List[GuessResult]:
        """Make a guess against a specific word."""
        params = {"guess": guess}
        response = self._make_request(f"/word/{word}", params)
        return [GuessResult.from_dict(item) for item in response]
