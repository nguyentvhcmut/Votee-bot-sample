#!/usr/bin/env python3
"""
Mock API Server for testing the Wordle Bot.
Simulates the Wordle-like puzzle API responses.
"""

import random
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MockAPIHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the mock API server."""
    
    def __init__(self, *args, **kwargs):
        # Predefined words for testing
        self.words = [
            'slate', 'crane', 'adieu', 'house', 'mouse', 'world', 'words', 'works',
            'worth', 'would', 'write', 'wrong', 'wrote', 'young', 'youth', 'about',
            'above', 'abuse', 'actor', 'acute', 'admit', 'adopt', 'adult', 'after',
            'again', 'agent', 'agree', 'ahead', 'alarm', 'album', 'alert', 'alien'
        ]
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """Handle GET requests."""
        parsed_url = urlparse(self.path)
        path = parsed_url.path
        query_params = parse_qs(parsed_url.query)
        
        logger.info(f"Request: {path} with params: {query_params}")
        
        if path == '/daily':
            self.handle_daily(query_params)
        elif path == '/random':
            self.handle_random(query_params)
        elif path.startswith('/word/'):
            word = path.split('/')[-1]
            self.handle_specific_word(word, query_params)
        else:
            self.send_error(404, "Not Found")
    
    def handle_daily(self, params):
        """Handle daily puzzle requests."""
        guess = params.get('guess', [''])[0]
        size = int(params.get('size', [5])[0])
        
        # Use a fixed daily word for consistency
        daily_word = 'slate'
        results = self.evaluate_guess(guess, daily_word, size)
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(results).encode())
    
    def handle_random(self, params):
        """Handle random word requests."""
        guess = params.get('guess', [''])[0]
        size = int(params.get('size', [5])[0])
        seed = params.get('seed', [None])[0]
        
        # Use seed for reproducible results
        if seed:
            random.seed(int(seed))
        
        # Pick a random word
        target_word = random.choice(self.words)
        results = self.evaluate_guess(guess, target_word, size)
        
        logger.info(f"Random word: {target_word}")
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(results).encode())
    
    def handle_specific_word(self, word, params):
        """Handle specific word requests."""
        guess = params.get('guess', [''])[0]
        
        results = self.evaluate_guess(guess, word, len(word))
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(results).encode())
    
    def evaluate_guess(self, guess, target_word, size):
        """Evaluate a guess against a target word."""
        if len(guess) != size:
            return []
        
        guess = guess.lower()
        target = target_word.lower()
        
        results = []
        
        # First pass: mark correct letters
        for i, (g, t) in enumerate(zip(guess, target)):
            if g == t:
                results.append({
                    'slot': i,
                    'guess': g,
                    'result': 'correct'
                })
            else:
                results.append({
                    'slot': i,
                    'guess': g,
                    'result': 'absent'  # Will be updated in second pass
                })
        
        # Second pass: mark present letters
        target_counts = {}
        for letter in target:
            target_counts[letter] = target_counts.get(letter, 0) + 1
        
        # Count correct letters to avoid double-counting
        correct_counts = {}
        for result in results:
            if result['result'] == 'correct':
                letter = result['guess']
                correct_counts[letter] = correct_counts.get(letter, 0) + 1
        
        # Mark present letters
        for i, result in enumerate(results):
            if result['result'] != 'correct':
                letter = result['guess']
                if letter in target_counts:
                    # Check if we haven't already marked enough of this letter as correct
                    correct_count = correct_counts.get(letter, 0)
                    if correct_count < target_counts[letter]:
                        result['result'] = 'present'
                        correct_counts[letter] = correct_counts.get(letter, 0) + 1
        
        return results
    
    def log_message(self, format, *args):
        """Override to reduce log noise."""
        pass


def run_mock_server(port=8000):
    """Run the mock API server."""
    server_address = ('', port)
    httpd = HTTPServer(server_address, MockAPIHandler)
    
    print(f"🚀 Mock API Server running on http://localhost:{port}")
    print("📋 Available endpoints:")
    print(f"  GET /daily?guess={{word}}&size={{length}}")
    print(f"  GET /random?guess={{word}}&size={{length}}&seed={{seed}}")
    print(f"  GET /word/{{word}}?guess={{guess}}")
    print("\n🎮 Test the bot with:")
    print(f"  python main.py --mode random --verbose")
    print("\n⏹️  Press Ctrl+C to stop the server")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Server stopped")
        httpd.shutdown()


if __name__ == "__main__":
    run_mock_server()
