# Deployment Guide - Pyrogram Bot

## Get Telegram API Credentials
1. Go to https://my.telegram.org/apps
2. Create new application
3. Copy API_ID and API_HASH

## Set Environment Variables (Heroku/Choreo)

| Key | Value |
|-----|-------|
| BOT_TOKEN | Your @BotFather token |
| API_ID | Your API ID from my.telegram.org |
| API_HASH | Your API Hash from my.telegram.org |
| MONGO_URI | mongodb+srv://... (Atlas) |
| MONGO_DB_NAME | fbot |

## Commands

- `/start` - Start bot
- `/help` - Help
- `/index -1001234567890` - Index ALL existing files from channel (500k files)
- `/count` - Show total indexed files
- Just send any filename to search!

## Indexing 500k Files

After deploying, run:
```
/index -1001234567890
```

The bot will index all existing files in that channel. This may take 1-2 hours for 500k files.

**Note:** Bot must be admin in the channel to index.

## Local Testing

```bash
pip install -r requirements.txt
python -m bot.main
```
