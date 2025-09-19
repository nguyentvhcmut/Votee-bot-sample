"""
AI Word Solver for Wordle-like puzzles.
Uses frequency analysis, pattern matching, and elimination strategies.
"""

import re
from typing import List, Set, Dict, Optional, Tuple
from collections import Counter, defaultdict
from dataclasses import dataclass
import logging

from api_client import GuessResult, ResultKind, GameState

logger = logging.getLogger(__name__)


@dataclass
class LetterConstraints:
    """Tracks constraints for each letter position."""
    correct_letters: Dict[int, str] = None  # position -> letter
    present_letters: Set[str] = None  # letters that are present but not in correct position
    absent_letters: Set[str] = None  # letters that are not in the word
    position_exclusions: Dict[int, Set[str]] = None  # position -> letters that can't be there
    
    def __post_init__(self):
        if self.correct_letters is None:
            self.correct_letters = {}
        if self.present_letters is None:
            self.present_letters = set()
        if self.absent_letters is None:
            self.absent_letters = set()
        if self.position_exclusions is None:
            self.position_exclusions = defaultdict(set)


class WordSolver:
    """AI solver for Wordle-like word puzzles."""
    
    def __init__(self, word_list: Optional[List[str]] = None):
        """
        Initialize the solver with a word list.
        If no word list provided, uses a basic English word list.
        """
        self.word_list = word_list or self._get_default_word_list()
        self.constraints = LetterConstraints()
        self.guess_history: List[str] = []
        
        # Letter frequency data for English (approximate)
        self.letter_frequencies = {
            'e': 12.7, 't': 9.1, 'a': 8.2, 'o': 7.5, 'i': 7.0, 'n': 6.7,
            's': 6.3, 'h': 6.1, 'r': 6.0, 'd': 4.3, 'l': 4.0, 'c': 2.8,
            'u': 2.8, 'm': 2.4, 'w': 2.4, 'f': 2.2, 'g': 2.0, 'y': 2.0,
            'p': 1.9, 'b': 1.3, 'v': 1.0, 'k': 0.8, 'j': 0.15, 'x': 0.15,
            'q': 0.10, 'z': 0.07
        }
    
    def _get_default_word_list(self) -> List[str]:
        """Get a default list of common 5-letter English words."""
        return [
            'about', 'above', 'abuse', 'actor', 'acute', 'admit', 'adopt', 'adult',
            'after', 'again', 'agent', 'agree', 'ahead', 'alarm', 'album', 'alert',
            'alien', 'align', 'alike', 'alive', 'allow', 'alone', 'along', 'alter',
            'among', 'anger', 'angle', 'angry', 'apart', 'apple', 'apply', 'arena',
            'argue', 'arise', 'array', 'aside', 'asset', 'avoid', 'awake', 'award',
            'aware', 'badly', 'basic', 'beach', 'began', 'begin', 'being', 'below',
            'bench', 'billy', 'birth', 'black', 'blame', 'blank', 'blind', 'block',
            'blood', 'board', 'boost', 'booth', 'bound', 'brain', 'brand', 'bread',
            'break', 'breed', 'brief', 'bring', 'broad', 'broke', 'brown', 'build',
            'built', 'buyer', 'cable', 'calif', 'carry', 'catch', 'cause', 'chain',
            'chair', 'chaos', 'charm', 'chart', 'chase', 'cheap', 'check', 'chest',
            'chief', 'child', 'china', 'chose', 'civil', 'claim', 'class', 'clean',
            'clear', 'click', 'climb', 'clock', 'close', 'cloud', 'coach', 'coast',
            'could', 'count', 'court', 'cover', 'craft', 'crash', 'crazy', 'cream',
            'crime', 'cross', 'crowd', 'crown', 'crude', 'curve', 'cycle', 'daily',
            'dance', 'dated', 'dealt', 'death', 'debut', 'delay', 'depth', 'doing',
            'doubt', 'dozen', 'draft', 'drama', 'drank', 'dream', 'dress', 'drill',
            'drink', 'drive', 'drove', 'dying', 'eager', 'early', 'earth', 'eight',
            'elite', 'empty', 'enemy', 'enjoy', 'enter', 'entry', 'equal', 'error',
            'event', 'every', 'exact', 'exist', 'extra', 'faith', 'false', 'fault',
            'fiber', 'field', 'fifth', 'fifty', 'fight', 'final', 'first', 'fixed',
            'flash', 'fleet', 'floor', 'fluid', 'focus', 'force', 'forth', 'forty',
            'forum', 'found', 'frame', 'frank', 'fraud', 'fresh', 'front', 'fruit',
            'fully', 'funny', 'giant', 'given', 'glass', 'globe', 'going', 'grace',
            'grade', 'grand', 'grant', 'grass', 'grave', 'great', 'green', 'gross',
            'group', 'grown', 'guard', 'guess', 'guest', 'guide', 'happy', 'harry',
            'heart', 'heavy', 'horse', 'hotel', 'house', 'human', 'ideal', 'image',
            'index', 'inner', 'input', 'issue', 'japan', 'jimmy', 'joint', 'jones',
            'judge', 'known', 'label', 'large', 'laser', 'later', 'laugh', 'layer',
            'learn', 'lease', 'least', 'leave', 'legal', 'level', 'lewis', 'light',
            'limit', 'links', 'lives', 'local', 'loose', 'lower', 'lucky', 'lunch',
            'lying', 'magic', 'major', 'maker', 'march', 'maria', 'match', 'maybe',
            'mayor', 'meant', 'media', 'metal', 'might', 'minor', 'minus', 'mixed',
            'model', 'money', 'month', 'moral', 'motor', 'mount', 'mouse', 'mouth',
            'movie', 'music', 'needs', 'never', 'newly', 'night', 'noise', 'north',
            'noted', 'novel', 'nurse', 'occur', 'ocean', 'offer', 'often', 'order',
            'other', 'ought', 'paint', 'panel', 'paper', 'party', 'peace', 'peter',
            'phase', 'phone', 'photo', 'piece', 'pilot', 'pitch', 'place', 'plain',
            'plane', 'plant', 'plate', 'point', 'pound', 'power', 'press', 'price',
            'pride', 'prime', 'print', 'prior', 'prize', 'proof', 'proud', 'prove',
            'queen', 'quick', 'quiet', 'quite', 'radio', 'raise', 'range', 'rapid',
            'ratio', 'reach', 'ready', 'realm', 'rebel', 'refer', 'relax', 'reply',
            'right', 'rigid', 'rival', 'river', 'robin', 'roger', 'roman', 'rough',
            'round', 'route', 'royal', 'rural', 'scale', 'scene', 'scope', 'score',
            'sense', 'serve', 'seven', 'shall', 'shape', 'share', 'sharp', 'sheet',
            'shelf', 'shell', 'shift', 'shine', 'shirt', 'shock', 'shoot', 'short',
            'shown', 'sided', 'since', 'sixth', 'sixty', 'sized', 'skill', 'sleep',
            'slide', 'small', 'smart', 'smile', 'smith', 'smoke', 'snake', 'snow',
            'solar', 'solid', 'solve', 'sorry', 'sound', 'south', 'space', 'spare',
            'speak', 'speed', 'spend', 'spent', 'split', 'spoke', 'sport', 'staff',
            'stage', 'stake', 'stand', 'start', 'state', 'steam', 'steel', 'steep',
            'steer', 'steps', 'stick', 'still', 'stock', 'stone', 'stood', 'store',
            'storm', 'story', 'strip', 'stuck', 'study', 'stuff', 'style', 'sugar',
            'suite', 'super', 'sweet', 'table', 'taken', 'taste', 'taxes', 'teach',
            'terms', 'thank', 'theft', 'their', 'theme', 'there', 'these', 'thick',
            'thing', 'think', 'third', 'those', 'three', 'threw', 'throw', 'thumb',
            'tight', 'times', 'tired', 'title', 'today', 'topic', 'total', 'touch',
            'tough', 'tower', 'track', 'trade', 'train', 'treat', 'trend', 'trial',
            'tribe', 'trick', 'tried', 'tries', 'truck', 'truly', 'trust', 'truth',
            'twice', 'under', 'undue', 'union', 'unity', 'until', 'upper', 'upset',
            'urban', 'usage', 'usual', 'valid', 'value', 'video', 'virus', 'visit',
            'vital', 'voice', 'waste', 'watch', 'water', 'wheel', 'where', 'which',
            'while', 'white', 'whole', 'whose', 'woman', 'women', 'world', 'worry',
            'worse', 'worst', 'worth', 'would', 'write', 'wrong', 'wrote', 'young',
            'youth'
        ]
    
    def update_constraints(self, guess_results: List[GuessResult]):
        """Update constraints based on guess results."""
        guess_word = ''.join(result.guess for result in guess_results)
        self.guess_history.append(guess_word)
        
        for result in guess_results:
            letter = result.guess.lower()
            position = result.slot
            
            if result.result == ResultKind.CORRECT:
                self.constraints.correct_letters[position] = letter
            elif result.result == ResultKind.PRESENT:
                self.constraints.present_letters.add(letter)
                self.constraints.position_exclusions[position].add(letter)
            elif result.result == ResultKind.ABSENT:
                # Only mark as absent if it's not present elsewhere
                if letter not in self.constraints.present_letters:
                    # Check if this letter appears in correct positions
                    is_correct_elsewhere = any(
                        pos != position and self.constraints.correct_letters.get(pos) == letter
                        for pos in range(len(guess_word))
                    )
                    if not is_correct_elsewhere:
                        self.constraints.absent_letters.add(letter)
        
        logger.info(f"Updated constraints: {self.constraints}")
    
    def get_valid_words(self) -> List[str]:
        """Get list of words that match current constraints."""
        valid_words = []
        
        for word in self.word_list:
            if self._word_matches_constraints(word):
                valid_words.append(word)
        
        return valid_words
    
    def _word_matches_constraints(self, word: str) -> bool:
        """Check if a word matches all current constraints."""
        word = word.lower()
        
        # Check correct letters
        for pos, letter in self.constraints.correct_letters.items():
            if pos >= len(word) or word[pos] != letter:
                return False
        
        # Check absent letters
        for letter in self.constraints.absent_letters:
            if letter in word:
                return False
        
        # Check present letters (must be in word but not in excluded positions)
        for letter in self.constraints.present_letters:
            if letter not in word:
                return False
            
            # Check position exclusions
            for pos, excluded_letters in self.constraints.position_exclusions.items():
                if pos < len(word) and word[pos] in excluded_letters:
                    return False
        
        return True
    
    def calculate_word_score(self, word: str) -> float:
        """Calculate a score for a word based on letter frequency and uniqueness."""
        word = word.lower()
        score = 0.0
        
        # Letter frequency score
        for letter in set(word):  # Use set to avoid double counting
            score += self.letter_frequencies.get(letter, 0.1)
        
        # Bonus for unique letters (no repeated letters)
        if len(set(word)) == len(word):
            score *= 1.2
        
        # Penalty for already guessed letters
        for letter in word:
            if letter in self.guess_history:
                score *= 0.5
        
        return score
    
    def get_best_guess(self) -> Optional[str]:
        """Get the best guess based on current constraints and scoring."""
        valid_words = self.get_valid_words()
        
        if not valid_words:
            logger.warning("No valid words found!")
            return None
        
        # If we have very few options, just pick the first one
        if len(valid_words) <= 2:
            return valid_words[0]
        
        # Score all valid words and pick the best one
        scored_words = [(word, self.calculate_word_score(word)) for word in valid_words]
        scored_words.sort(key=lambda x: x[1], reverse=True)
        
        best_word = scored_words[0][0]
        logger.info(f"Best guess: {best_word} (score: {scored_words[0][1]:.2f})")
        logger.info(f"Top 5 options: {[w[0] for w in scored_words[:5]]}")
        
        return best_word
    
    def get_opening_guess(self) -> str:
        """Get a good opening guess based on letter frequency analysis."""
        # Common good opening words for Wordle
        opening_words = ['slate', 'crane', 'adieu', 'audio', 'raise', 'arise', 'irate']
        
        # Filter to words in our word list
        valid_openers = [word for word in opening_words if word in self.word_list]
        
        if valid_openers:
            return valid_openers[0]
        
        # Fallback: pick highest scoring word
        return self.get_best_guess() or 'slate'
    
    def reset(self):
        """Reset the solver state for a new game."""
        self.constraints = LetterConstraints()
        self.guess_history = []
