#!/usr/bin/env python3
"""
Flashcard Study App with Spaced Repetition (SM-2 Algorithm)
A complete flashcard application for efficient learning
"""

import sqlite3
import json
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, redirect, url_for
from dateutil.relativedelta import relativedelta
import random
import math

app = Flask(__name__)
DB_FILE = 'flashcards.db'

class SpacedRepetition:
    """SM-2 Spaced Repetition Algorithm Implementation"""
    
    @staticmethod
    def calculate_next_review(easiness, interval, repetitions):
        """Calculate next review interval using SM-2 algorithm"""
        if easiness < 1.3:
            easiness = 1.3
        
        next_interval = interval * easiness
        repetitions += 1
        
        return next_interval, repetitions, easiness
    
    @staticmethod
    def update_easiness(easiness, quality):
        """Update easiness factor based on response quality (0-5)"""
        quality = max(0, min(5, quality))
        easiness += (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
        return max(1.3, easiness)

class FlashcardDatabase:
    """Database operations for flashcards"""
    
    def __init__(self, db_file):
        self.db_file = db_file
        self.init_database()
    
    def init_database(self):
        """Initialize database tables"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS decks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS cards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                deck_id INTEGER,
                front TEXT NOT NULL,
                back TEXT NOT NULL,
                easiness REAL DEFAULT 2.5,
                interval INTEGER DEFAULT 1,
                repetitions INTEGER DEFAULT 0,
                next_review TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (deck_id) REFERENCES decks (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS study_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                card_id INTEGER,
                quality INTEGER,
                study_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (card_id) REFERENCES cards (id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def get_connection(self):
        """Get database connection"""
        return sqlite3.connect(self.db_file)
    
    def create_deck(self, name, description):
        """Create a new deck"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute(
                "INSERT INTO decks (name, description) VALUES (?, ?)",
                (name, description)
            )
            deck_id = cursor.lastrowid
            conn.commit()
            return deck_id
        except sqlite3.IntegrityError:
            return None
        finally:
            conn.close()
    
    def get_decks(self):
        """Get all decks"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT d.*, COUNT(c.id) as card_count
            FROM decks d
            LEFT JOIN cards c ON d.id = c.deck_id
            GROUP BY d.id
            ORDER BY d.created_at DESC
        ''')
        
        decks = cursor.fetchall()
        conn.close()
        return decks
    
    def create_card(self, deck_id, front, back):
        """Create a new flashcard"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "INSERT INTO cards (deck_id, front, back) VALUES (?, ?, ?)",
            (deck_id, front, back)
        )
        
        card_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return card_id
    
    def get_cards(self, deck_id):
        """Get all cards in a deck"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT * FROM cards WHERE deck_id = ? ORDER BY created_at DESC",
            (deck_id,)
        )
        
        cards = cursor.fetchall()
        conn.close()
        return cards
    
    def get_due_cards(self, deck_id):
        """Get cards that are due for review"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM cards 
            WHERE deck_id = ? AND next_review <= datetime('now')
            ORDER BY next_review ASC
            LIMIT 50
        ''', (deck_id,))
        
        cards = cursor.fetchall()
        conn.close()
        return cards
    
    def update_card_review(self, card_id, quality):
        """Update card after review"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Get current card data
        cursor.execute(
            "SELECT easiness, interval, repetitions FROM cards WHERE id = ?",
            (card_id,)
        )
        card_data = cursor.fetchone()
        
        if card_data:
            easiness, interval, repetitions = card_data
            
            # Update easiness based on quality
            new_easiness = SpacedRepetition.update_easiness(easiness, quality)
            
            # Calculate next interval
            next_interval, new_repetitions = SpacedRepetition.calculate_next_review(
                new_easiness, interval, repetitions
            )
            
            # Calculate next review date
            next_review = datetime.now() + timedelta(days=next_interval)
            
            # Update card
            cursor.execute('''
                UPDATE cards 
                SET easiness = ?, interval = ?, repetitions = ?, next_review = ?
                WHERE id = ?
            ''', (new_easiness, next_interval, new_repetitions, next_review, card_id))
            
            # Record study session
            cursor.execute(
                "INSERT INTO study_sessions (card_id, quality) VALUES (?, ?)",
                (card_id, quality)
            )
            
            conn.commit()
        
        conn.close()
    
    def get_deck_stats(self, deck_id):
        """Get statistics for a deck"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT 
                COUNT(*) as total_cards,
                COUNT(CASE WHEN next_review <= datetime('now') THEN 1 END) as due_cards,
                AVG(easiness) as avg_easiness
            FROM cards 
            WHERE deck_id = ?
        ''', (deck_id,))
        
        stats = cursor.fetchone()
        conn.close()
        return stats

# Initialize database
db = FlashcardDatabase(DB_FILE)

@app.route('/')
def index():
    """Home page with deck list"""
    decks = db.get_decks()
    return render_template('index.html', decks=decks)

@app.route('/deck/<int:deck_id>')
def deck_view(deck_id):
    """Deck view with cards"""
    decks = db.get_decks()
    deck = next((d for d in decks if d[0] == deck_id), None)
    
    if not deck:
        return "Deck not found", 404
    
    cards = db.get_cards(deck_id)
    stats = db.get_deck_stats(deck_id)
    
    return render_template('deck.html', deck=deck, cards=cards, stats=stats)

@app.route('/study/<int:deck_id>')
def study_mode(deck_id):
    """Study mode with spaced repetition"""
    decks = db.get_decks()
    deck = next((d for d in decks if d[0] == deck_id), None)
    
    if not deck:
        return "Deck not found", 404
    
    due_cards = db.get_due_cards(deck_id)
    
    if not due_cards:
        return render_template('study_complete.html', deck=deck)
    
    # Randomize card order for study session
    random.shuffle(due_cards)
    
    return render_template('study.html', deck=deck, cards=due_cards, current_index=0)

@app.route('/api/create_deck', methods=['POST'])
def create_deck():
    """Create new deck API"""
    data = request.get_json()
    name = data.get('name', '').strip()
    description = data.get('description', '').strip()
    
    if not name:
        return jsonify({'error': 'Deck name is required'}), 400
    
    deck_id = db.create_deck(name, description)
    
    if deck_id:
        return jsonify({'deck_id': deck_id, 'message': 'Deck created successfully'})
    else:
        return jsonify({'error': 'Deck name already exists'}), 400

@app.route('/api/create_card', methods=['POST'])
def create_card():
    """Create new card API"""
    data = request.get_json()
    deck_id = data.get('deck_id')
    front = data.get('front', '').strip()
    back = data.get('back', '').strip()
    
    if not deck_id or not front or not back:
        return jsonify({'error': 'Deck ID, front, and back are required'}), 400
    
    card_id = db.create_card(deck_id, front, back)
    
    if card_id:
        return jsonify({'card_id': card_id, 'message': 'Card created successfully'})
    else:
        return jsonify({'error': 'Failed to create card'}), 500

@app.route('/api/review_card', methods=['POST'])
def review_card():
    """Review card API"""
    data = request.get_json()
    card_id = data.get('card_id')
    quality = data.get('quality')
    
    if not card_id or quality is None:
        return jsonify({'error': 'Card ID and quality are required'}), 400
    
    if not 0 <= quality <= 5:
        return jsonify({'error': 'Quality must be between 0 and 5'}), 400
    
    db.update_card_review(card_id, quality)
    
    return jsonify({'message': 'Review recorded successfully'})

@app.route('/api/decks')
def get_decks():
    """Get all decks API"""
    decks = db.get_decks()
    return jsonify(decks)

@app.route('/api/deck/<int:deck_id>/stats')
def get_deck_stats(deck_id):
    """Get deck statistics API"""
    stats = db.get_deck_stats(deck_id)
    return jsonify(stats)

# HTML Templates
@app.template_filter('datetime')
def datetime_filter(value):
    """Format datetime for display"""
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace('Z', '+00:00'))
    return value.strftime('%Y-%m-%d %H:%M')

@app.template_filter('days_until')
def days_until_filter(value):
    """Calculate days until review"""
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace('Z', '+00:00'))
    
    delta = value - datetime.now()
    days = delta.days
    
    if days < 0:
        return "Due"
    elif days == 0:
        return "Today"
    elif days == 1:
        return "Tomorrow"
    else:
        return f"{days} days"

HTML_TEMPLATES = {
    'index.html': '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Flashcard Study App</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: Arial, sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; min-height: 100vh; }
        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
        .header { text-align: center; margin-bottom: 30px; }
        .header h1 { font-size: 2.5em; margin-bottom: 10px; }
        .decks { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 20px; }
        .deck { background: rgba(255, 255, 255, 0.1); backdrop-filter: blur(10px); border-radius: 15px; padding: 20px; border: 1px solid rgba(255, 255, 255, 0.2); transition: transform 0.3s ease; }
        .deck:hover { transform: translateY(-5px); }
        .deck h3 { font-size: 1.5em; margin-bottom: 10px; color: #4dabf7; }
        .deck p { opacity: 0.8; margin-bottom: 15px; }
        .deck-stats { display: flex; gap: 20px; margin-top: 15px; }
        .stat { text-align: center; }
        .stat-number { font-size: 1.5em; font-weight: bold; display: block; }
        .stat-label { font-size: 0.9em; opacity: 0.7; }
        .actions { margin-top: 20px; }
        .btn { padding: 10px 20px; border: none; border-radius: 8px; cursor: pointer; font-size: 16px; margin-right: 10px; transition: all 0.3s ease; background: rgba(255, 255, 255, 0.2); color: white; border: 1px solid rgba(255, 255, 255, 0.3); }
        .btn:hover { background: rgba(255, 255, 255, 0.3); transform: translateY(-2px); }
        .btn.primary { background: #4CAF50; border: 1px solid #4CAF50; }
        .btn.primary:hover { background: #45a049; }
        .create-deck { background: rgba(255, 255, 255, 0.1); backdrop-filter: blur(10px); border-radius: 15px; padding: 30px; margin-bottom: 30px; border: 1px solid rgba(255, 255, 255, 0.2); }
        .create-deck h2 { margin-bottom: 20px; }
        .form-group { margin-bottom: 15px; }
        .form-group label { display: block; margin-bottom: 5px; font-weight: 500; }
        .form-group input, .form-group textarea { width: 100%; padding: 10px; border: 1px solid rgba(255, 255, 255, 0.3); border-radius: 6px; background: rgba(255, 255, 255, 0.1); color: white; font-size: 14px; }
        .form-group textarea { resize: vertical; min-height: 80px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📚 Flashcard Study App</h1>
            <p>Learn efficiently with spaced repetition</p>
        </div>
        
        <div class="create-deck">
            <h2>➕ Create New Deck</h2>
            <form id="createDeckForm">
                <div class="form-group">
                    <label for="deckName">Deck Name</label>
                    <input type="text" id="deckName" required>
                </div>
                <div class="form-group">
                    <label for="deckDescription">Description</label>
                    <textarea id="deckDescription"></textarea>
                </div>
                <button type="submit" class="btn primary">Create Deck</button>
            </form>
        </div>
        
        <div class="decks">
            {% for deck in decks %}
            <div class="deck">
                <h3>{{ deck[1] }}</h3>
                <p>{{ deck[2] or 'No description' }}</p>
                <div class="deck-stats">
                    <div class="stat">
                        <span class="stat-number">{{ deck[3] or 0 }}</span>
                        <span class="stat-label">Cards</span>
                    </div>
                    <div class="stat">
                        <span class="stat-number">{{ deck[4] or 0 }}</span>
                        <span class="stat-label">Due</span>
                    </div>
                </div>
                <div class="actions">
                    <a href="/deck/{{ deck[0] }}" class="btn primary">Study</a>
                    <a href="/deck/{{ deck[0] }}" class="btn">Manage</a>
                </div>
            </div>
            {% endfor %}
        </div>
    </div>
    
    <script>
        document.getElementById('createDeckForm').addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const name = document.getElementById('deckName').value;
            const description = document.getElementById('deckDescription').value;
            
            try {
                const response = await fetch('/api/create_deck', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name, description })
                });
                
                if (response.ok) {
                    document.getElementById('createDeckForm').reset();
                    location.reload();
                } else {
                    const data = await response.json();
                    alert('Error: ' + data.error);
                }
            } catch (error) {
                alert('Error: ' + error.message);
            }
        });
    </script>
</body>
</html>
    ''',
    
    'study.html': '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Study Mode</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: Arial, sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; min-height: 100vh; }
        .study-container { max-width: 800px; margin: 0 auto; padding: 20px; }
        .progress { background: rgba(255, 255, 255, 0.1); backdrop-filter: blur(10px); border-radius: 15px; padding: 20px; margin-bottom: 20px; border: 1px solid rgba(255, 255, 255, 0.2); }
        .progress-bar { width: 100%; height: 20px; background: rgba(255, 255, 255, 0.2); border-radius: 10px; overflow: hidden; margin-bottom: 10px; }
        .progress-fill { height: 100%; background: #4CAF50; transition: width 0.3s ease; }
        .card-container { background: rgba(255, 255, 255, 0.1); backdrop-filter: blur(10px); border-radius: 15px; padding: 40px; text-align: center; border: 1px solid rgba(255, 255, 255, 0.2); }
        .flashcard { background: white; color: #333; border-radius: 10px; padding: 30px; min-height: 200px; display: flex; align-items: center; justify-content: center; font-size: 1.2em; margin-bottom: 20px; box-shadow: 0 10px 25px rgba(0, 0, 0, 0.2); }
        .quality-buttons { display: flex; gap: 10px; justify-content: center; }
        .quality-btn { padding: 15px 25px; border: none; border-radius: 8px; cursor: pointer; font-size: 16px; transition: all 0.3s ease; }
        .quality-btn:hover { transform: translateY(-2px); }
        .quality-0 { background: #f44336; color: white; }
        .quality-1 { background: #ff9800; color: white; }
        .quality-2 { background: #ff9800; color: white; }
        .quality-3 { background: #2196f3; color: white; }
        .quality-4 { background: #4caf50; color: white; }
        .quality-5 { background: #4caf50; color: white; }
        .stats { text-align: center; margin-top: 20px; font-size: 1.1em; }
        .hidden { display: none; }
    </style>
</head>
<body>
    <div class="study-container">
        <div class="progress">
            <h2>{{ deck[1] }} - Study Mode</h2>
            <div class="progress-bar">
                <div class="progress-fill" id="progressFill" style="width: 0%"></div>
            </div>
            <div class="stats">
                Card <span id="currentCard">1</span> of <span id="totalCards">{{ cards|length }}</span>
            </div>
        </div>
        
        <div class="card-container">
            <div id="flashcard" class="flashcard">
                Click to reveal answer
            </div>
            <div id="answer" class="hidden">
                <div class="quality-buttons">
                    <button class="quality-btn quality-0" onclick="rateCard(0)">Again (0)</button>
                    <button class="quality-btn quality-1" onclick="rateCard(1)">Hard (1)</button>
                    <button class="quality-btn quality-2" onclick="rateCard(2)">Good (2)</button>
                    <button class="quality-btn quality-3" onclick="rateCard(3)">Easy (3)</button>
                    <button class="quality-btn quality-4" onclick="rateCard(4)">Easy (4)</button>
                    <button class="quality-btn quality-5" onclick="rateCard(5)">Perfect (5)</button>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        const cards = {{ cards|tojson }};
        let currentCardIndex = 0;
        let isShowingAnswer = false;
        
        const flashcardEl = document.getElementById('flashcard');
        const answerEl = document.getElementById('answer');
        const progressFill = document.getElementById('progressFill');
        const currentCardEl = document.getElementById('currentCard');
        const totalCardsEl = document.getElementById('totalCards');
        
        function showCard() {
            if (currentCardIndex >= cards.length) {
                window.location.href = '/deck/{{ deck[0] }}';
                return;
            }
            
            const card = cards[currentCardIndex];
            flashcardEl.textContent = isShowingAnswer ? card.back : card.front;
            flashcardEl.onclick = toggleAnswer;
            
            updateProgress();
        }
        
        function toggleAnswer() {
            isShowingAnswer = !isShowingAnswer;
            showCard();
        }
        
        function updateProgress() {
            const progress = ((currentCardIndex + 1) / cards.length) * 100;
            progressFill.style.width = progress + '%';
            currentCardEl.textContent = currentCardIndex + 1;
        }
        
        async function rateCard(quality) {
            const card = cards[currentCardIndex];
            
            try {
                const response = await fetch('/api/review_card', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ card_id: card.id, quality })
                });
                
                if (response.ok) {
                    currentCardIndex++;
                    isShowingAnswer = false;
                    showCard();
                } else {
                    const data = await response.json();
                    alert('Error: ' + data.error);
                }
            } catch (error) {
                alert('Error: ' + error.message);
            }
        }
        
        // Initialize
        showCard();
    </script>
</body>
</html>
    '''
}

def render_template(template_name, **context):
    """Simple template renderer"""
    template = HTML_TEMPLATES.get(template_name, '')
    for key, value in context.items():
        template = template.replace('{{ ' + key + ' }}', str(value))
    return template

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
