# File Search Bot - Technical Plan

## Project Overview
- **Bot Type**: Telegram File Search Bot
- **Language**: Python
- **Database**: MongoDB Atlas
- **File Storage**: Telegram Channels (bot as admin)
- **Hosting**: Heroku or Choreo.dev
- **Scale**: 500,000+ files (growing)

---

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Telegram      │     │   Python Bot     │     │   MongoDB       │
│   User          │────▶│   (pyTelegram    │────▶│   Atlas         │
│                 │◀────│    BotAPI)       │◀────│                 │
└─────────────────┘     └──────────────────┘     └─────────────────┘
                               │
                               ▼
                        ┌──────────────────┐
                        │  Telegram        │
                        │  Channel (files) │
                        └──────────────────┘
```

---

## Why This Approach?

### 1. MongoDB Atlas (Recommended)
- **Free tier** (512MB) sufficient for metadata
- **Text indexes** built-in for fuzzy search
- **Horizontal scaling** available when needed
- **Atlas Search** (Lucene) can be enabled for advanced fuzzy matching

### 2. Telegram Channels for File Storage
- **Free unlimited storage** (Telegram's servers)
- **No bandwidth costs** for file hosting
- **Bot as admin** → can forward file_id to users without exposing channel
- **Fast delivery** via Telegram's CDN

### 3. Python with pyTelegramBotAPI
- **Lightweight** and well-maintained
- **Easy callback queries** for pagination
- **async version available** for better performance

---

## Database Schema (MongoDB)

```python
# Collection: files
{
    "_id": ObjectId,
    "file_id": "string",           # Telegram file_id
    "file_name": "string",         # Original filename
    "file_type": "string",         # Extension (pdf, mp4, etc.)
    "file_size": int,              # Size in bytes
    "channel_id": int,             # Source channel ID
    "message_id": int,            # Message ID in channel
    "uploaded_at": datetime,      # When indexed
    "file_unique_id": "string"    # Telegram unique ID
}

# Indexes (Critical for 500k+ files):
- file_name (text index for search)
- file_type
- uploaded_at
```

### Index Strategy for Fast Search
```javascript
// Text index for fuzzy search
db.files.createIndex({ "file_name": "text" }, { "default_language": "english" })

// For faster prefix searches
db.files.createIndex({ "file_name": 1 })
```

---

## Key Features

### 1. File Indexing
- Bot detects new messages in channel (via admin rights)
- Extracts: filename, file_id, size, type
- Stores in MongoDB with text index

### 2. Search System
- **Fuzzy/Partial search** using MongoDB text search
- **Pagination**: 10 results per page
- **Inline keyboard** with prev/next buttons

### 3. Pagination UI
```
┌────────────────────────────────────┐
│ 📄 Results 1-10 of 500            │
├────────────────────────────────────┤
│ 1. filename1.pdf      📎 [Send]   │
│ 2. filename2.mp4      📎 [Send]   │
│ ...                                │
├────────────────────────────────────┤
│ [◀ Prev]  [📤 Send All]  [Next ▶] │
└────────────────────────────────────┘
```

### 4. Send All Feature
- Callback query sends all 10 files in one go
- Uses Telegram's `sendMediaGroup` for batch sending

---

## Environment Variables

```env
# Required
BOT_TOKEN=your_telegram_bot_token
MONGO_URI=mongodb+srv://...
MONGO_DB_NAME=fbot

# Optional
ADMIN_IDS=123456789,987654321
LOG_CHANNEL=-1001234567890
```

---

## Project Structure

```
fBOT/
├── bot/
│   ├── __init__.py
│   ├── main.py           # Entry point
│   ├── config.py         # Environment variables
│   ├── database/
│   │   ├── __init__.py
│   │   ├── mongo.py      # MongoDB connection
│   │   └── models.py    # Schema definitions
│   ├── handlers/
│   │   ├── __init__.py
│   │   ├── commands.py  # /start, /help
│   │   ├── search.py    # Search logic
│   │   ├── callback.py  # Pagination callbacks
│   │   └── indexer.py   # File indexing
│   └── utils/
│       ├── __init__.py
│       └── helpers.py
├── requirements.txt
├── Procfile              # For Heroku
└── .env.example
```

---

## Performance Optimizations (500k+ Files)

### 1. MongoDB Optimizations
- **Text index** for search queries
- **Projection** - only fetch needed fields
- **Limit + Skip** for pagination
- **Connection pooling** via PyMongo

### 2. Bot Optimizations
- **Async operations** where possible
- **Cache recent searches** (optional Redis)
- **Batch inserts** when indexing

### 3. Pagination Strategy
```python
# Efficient pagination using skip/limit
page = int(callback_data["page"])
limit = 10
files = collection.find(
    {"$text": {"$search": query}}
).skip((page-1) * limit).limit(limit)
```

---

## Deployment

### Heroku
```
- Create Heroku app
- Add buildpack: heroku/python
- Set config vars (BOT_TOKEN, MONGO_URI, etc.)
- Deploy via git
```

### Choreo.dev
```
- Connect GitHub repo
- Set environment variables
- Deploy as Python application
```

---

## Implementation Steps

1. **Setup**: Create project structure, virtual env
2. **Database**: Connect MongoDB, create indexes
3. **Bot Core**: Setup pyTelegramBotAPI, handlers
4. **Indexing**: Implement channel message listener
5. **Search**: Implement text search + pagination
6. **UI**: Build inline keyboard with Send All
7. **Testing**: Test with sample files
8. **Deploy**: Push to Heroku/Choreo

---

## Dependencies

```
pyTelegramBotAPI>=4.12.0
pymongo>=4.3.0
python-dotenv>=1.0.0
```

---

## Why This Is The Right Approach

| Requirement | Solution |
|------------|----------|
| **500k+ files** | MongoDB text index handles millions |
| **Fast search** | Text index + proper query optimization |
| **Free storage** | Telegram channels (no cost) |
| **Pagination** | MongoDB skip/limit with inline keyboards |
| **Send all** | Telegram sendMediaGroup API |
| **Easy deploy** | Heroku/Choreo with env variables |
| **Fuzzy search** | MongoDB text search with stemming |

---

## Notes

- Bot needs **admin rights** in channel to track new files
- For better fuzzy search, consider **MongoDB Atlas Search** (requires paid tier)
- Default MongoDB text search is adequate for most use cases
- Files are never stored in DB - only metadata + file_id

