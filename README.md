# Flashcard Study App with Spaced Repetition

A complete flashcard application implementing the SM-2 spaced repetition algorithm for efficient learning.

## Features

- **SM-2 Algorithm**: Scientific spaced repetition scheduling
- **Deck Management**: Create and organize multiple decks
- **Study Mode**: Interactive flashcard review system
- **Quality Ratings**: 5-level quality assessment (0-5)
- **Progress Tracking**: Visual progress indicators
- **SQLite Database**: Persistent data storage
- **Web Interface**: Clean, responsive design
- **REST API**: Full CRUD operations

## Quick Start

1. **Install dependencies**:
```bash
pip install flask python-dateutil
```

2. **Run the application**:
```bash
python app.py
```

3. **Open browser**: Navigate to `http://localhost:5000`

## Usage

### Creating Decks
1. Enter deck name (required)
2. Add optional description
3. Click "Create Deck"

### Adding Flashcards
1. Navigate to deck management
2. Add front and back of card
3. Cards are automatically scheduled for review

### Study Mode
1. Click "Study" on any deck
2. View due cards in spaced order
3. Click card to reveal answer
4. Rate quality (0=Again, 1=Hard, 2=Good, 3=Easy, 4=Easy, 5=Perfect)
5. Next card appears automatically

## SM-2 Algorithm

### Quality Ratings
- **0 (Again)**: Complete blackout, forgot completely
- **1 (Hard)**: Incorrect response, but remembered with effort
- **2 (Good)**: Correct response, but required effort
- **3 (Easy)**: Correct response, easy to recall
- **4 (Easy)**: Correct response, very easy
- **5 (Perfect)**: Perfect response, no effort needed

### Spacing Formula
The algorithm calculates next review intervals based on:
- Current easiness factor (starts at 2.5)
- Repetition count
- Quality rating
- Previous interval

## Database Schema

### decks table
- `id` - Primary key
- `name` - Deck name (unique)
- `description` - Optional description
- `created_at` - Creation timestamp

### cards table
- `id` - Primary key
- `deck_id` - Foreign key to decks
- `front` - Card front content
- `back` - Card back content
- `easiness` - SM-2 easiness factor
- `interval` - Days until next review
- `repetitions` - Number of successful reviews
- `next_review` - Scheduled review date
- `created_at` - Creation timestamp

### study_sessions table
- `id` - Primary key
- `card_id` - Foreign key to cards
- `quality` - Review quality (0-5)
- `study_time` - Review timestamp

## API Endpoints

### Deck Management
- `GET /` - Home page with deck list
- `GET /deck/<id>` - Deck view with cards
- `GET /study/<id>` - Study mode for deck
- `POST /api/create_deck` - Create new deck
- `GET /api/decks` - Get all decks

### Card Management
- `POST /api/create_card` - Create new card
- `POST /api/review_card` - Record card review
- `GET /api/deck/<id>/stats` - Get deck statistics

## Study Workflow

### Daily Study Session
1. Open app and view due cards
2. Study cards in scheduled order
3. Rate each card honestly
4. Complete session when no more due cards
5. Return tomorrow for next reviews

### Progress Tracking
- Visual progress bar during study sessions
- Card count statistics per deck
- Due card indicators
- Study session history

## Configuration

### Port
Default port is 5000. Modify in `app.py`:
```python
app.run(debug=True, host='0.0.0.0', port=8080)
```

### Database
SQLite database file: `flashcards.db` (created automatically)

## Features Details

### Spaced Repetition
- Implements original SM-2 algorithm
- Automatic interval calculation
- Easiness factor adjustment
- Quality-based scheduling

### User Experience
- Clean, distraction-free study interface
- Large, readable card text
- Responsive design for mobile
- No JavaScript dependencies

### Data Management
- Persistent SQLite storage
- Automatic schema creation
- Data integrity constraints
- Export/import capabilities

## Browser Support

All modern browsers:
- Chrome 80+
- Firefox 75+
- Safari 13+
- Edge 80+

## Mobile Support

- Responsive design adapts to screen size
- Touch-friendly buttons
- Large tap targets
- Optimized for mobile study sessions

## Performance

- Efficient database queries
- Minimal memory usage
- Fast card loading
- Smooth animations
- Offline capable

## Security

- Input validation on all endpoints
- SQL injection prevention
- XSS protection in templates
- Secure file handling

## Extension Ideas

### Future Enhancements
- Image and audio card support
- Advanced statistics dashboard
- Card import/export (CSV, JSON)
- Multiple study modes
- Card templates
- Study streaks and gamification

### Integration Possibilities
- Anki deck import/export
- Cloud synchronization
- Mobile app companion
- Browser extension
- API for third-party apps

## License

MIT License
