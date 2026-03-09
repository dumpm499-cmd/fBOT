import os
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, InputMediaDocument
from pymongo import MongoClient

API_ID = int(os.getenv("API_ID") or 0)
API_HASH = os.getenv("API_HASH")
BOT_TOKEN = os.getenv("BOT_TOKEN")
MONGO_URI = os.getenv("MONGO_URI")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "fbot")

INDEX_CHANNELS = os.getenv("INDEX_CHANNELS", "").split(",") if os.getenv("INDEX_CHANNELS") else []
INDEX_CHANNELS = [int(c) for c in INDEX_CHANNELS if c]

app = Client("bot_session", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)

mongo_client = MongoClient(MONGO_URI)
db = mongo_client[MONGO_DB_NAME]
files_db = db.files

files_db.create_index([("file_name", "text")], default_language="english")
files_db.create_index([("file_name", 1)])

def get_ext(name):
    return name.rsplit(".", 1)[1].lower() if "." in str(name) else "unknown"

async def index_channel(client, channel_id):
    indexed = 0
    batch = []
    
    async for message in client.get_chat_history(channel_id, limit=None):
        if message.document:
            doc = message.document
            file_name = doc.file_name or f"doc_{message.id}"
            batch.append({
                "file_id": doc.file_id,
                "file_name": file_name,
                "file_type": get_ext(file_name),
                "file_size": doc.file_size,
                "channel_id": channel_id,
                "message_id": message.id,
                "file_unique_id": doc.file_unique_id
            })
            indexed += 1
            
        elif message.video:
            batch.append({
                "file_id": message.video.file_id,
                "file_name": f"video_{message.id}.mp4",
                "file_type": "mp4",
                "file_size": message.video.file_size,
                "channel_id": channel_id,
                "message_id": message.id,
                "file_unique_id": message.video.file_unique_id
            })
            indexed += 1
            
        elif message.audio:
            name = message.audio.file_name or f"audio_{message.id}"
            batch.append({
                "file_id": message.audio.file_id,
                "file_name": name,
                "file_type": get_ext(name),
                "file_size": message.audio.file_size,
                "channel_id": channel_id,
                "message_id": message.id,
                "file_unique_id": message.audio.file_unique_id
            })
            indexed += 1
            
        elif message.photo:
            batch.append({
                "file_id": message.photo[-1].file_id,
                "file_name": f"photo_{message.id}.jpg",
                "file_type": "jpg",
                "file_size": message.photo[-1].file_size,
                "channel_id": channel_id,
                "message_id": message.id,
                "file_unique_id": message.photo[-1].file_unique_id
            })
            indexed += 1
        
        if len(batch) >= 100:
            files_db.insert_many(batch)
            batch = []
            print(f"Indexed {indexed}...")
    
    if batch:
        files_db.insert_many(batch)
    
    return indexed

@app.on_message(filters.command("start"))
async def start(client, message):
    await message.reply("👋 File Search Bot\n\nSend any filename to search!")

@app.on_message(filters.command("help"))
async def help_cmd(client, message):
    await message.reply("📚 /start - Start bot\n/search - Search files\n/index - Index channel (admin)")

@app.on_message(filters.command("index"))
async def index_cmd(client, message):
    if len(message.command) < 2:
        if INDEX_CHANNELS:
            channels = INDEX_CHANNELS
        else:
            await message.reply("Usage: /index -1001234567890\nOr set INDEX_CHANNELS in env vars")
            return
    else:
        channels = [int(message.command[1])]
    
    total_all = 0
    for channel_id in channels:
        await message.reply(f"🔄 Indexing channel {channel_id}...\nThis may take hours for 500k files.")
        try:
            total = await index_channel(client, channel_id)
            total_all += total
            await message.reply(f"✅ Indexed {total} files from {channel_id}")
        except Exception as e:
            await message.reply(f"❌ Error indexing {channel_id}: {str(e)}")
    
    await message.reply(f"🎉 Done! Total indexed: {total_all}")

@app.on_message(filters.command("count"))
async def count_cmd(client, message):
    total = files_db.count_documents({})
    await message.reply(f"📊 Total indexed: {total}")

@app.on_message()
async def search_handler(client, message):
    if message.text and not message.text.startswith("/"):
        query = message.text.strip()
        if len(query) < 2:
            return
        
        page = 1
        limit = 10
        skip = (page - 1) * limit
        
        results = list(files_db.find(
            {"$text": {"$search": query}},
            {"score": {"$meta": "textScore"}, "file_id": 1, "file_name": 1, "file_size": 1}
        ).sort([("score", {"$meta": "textScore"})]).skip(skip).limit(limit))
        
        total = files_db.count_documents({"$text": {"$search": query}})
        
        if not results:
            await message.reply("❌ No results found.")
            return
        
        text = f"🔍 <b>Results for:</b> {query}\n"
        text += f"📄 Showing {len(results)} of {total}\n\n"
        
        for i, r in enumerate(results, 1):
            size = r.get("file_size", 0)
            size_str = f"{size/1024/1024:.1f} MB" if size > 1024*1024 else f"{size/1024:.1f} KB"
            text += f"{i}. {r['file_name']} ({size_str})\n"
        
        keyboard = [[
            InlineKeyboardButton("📤 Send All", callback_data=f"sendall_{query}_{page}")
        ]]
        
        for i, r in enumerate(results):
            keyboard.append([InlineKeyboardButton(f"📎 {r['file_name'][:30]}", callback_data=f"file_{r['file_id']}")])
        
        await message.reply(text, reply_markup=InlineKeyboardMarkup(keyboard))

@app.on_message(filters.chat_type.channel)
async def new_file_handler(client, message):
    channel_id = message.chat.id
    
    if INDEX_CHANNELS and channel_id not in INDEX_CHANNELS:
        return
    
    batch = []
    
    if message.document:
        doc = message.document
        name = doc.file_name or f"doc_{message.id}"
        batch.append({
            "file_id": doc.file_id,
            "file_name": name,
            "file_type": get_ext(name),
            "file_size": doc.file_size,
            "channel_id": channel_id,
            "message_id": message.id,
            "file_unique_id": doc.file_unique_id
        })
    elif message.video:
        batch.append({
            "file_id": message.video.file_id,
            "file_name": f"video_{message.id}.mp4",
            "file_type": "mp4",
            "file_size": message.video.file_size,
            "channel_id": channel_id,
            "message_id": message.id,
            "file_unique_id": message.video.file_unique_id
        })
    elif message.audio:
        name = message.audio.file_name or f"audio_{message.id}"
        batch.append({
            "file_id": message.audio.file_id,
            "file_name": name,
            "file_type": get_ext(name),
            "file_size": message.audio.file_size,
            "channel_id": channel_id,
            "message_id": message.id,
            "file_unique_id": message.audio.file_unique_id
        })
    elif message.photo:
        batch.append({
            "file_id": message.photo[-1].file_id,
            "file_name": f"photo_{message.id}.jpg",
            "file_type": "jpg",
            "file_size": message.photo[-1].file_size,
            "channel_id": channel_id,
            "message_id": message.id,
            "file_unique_id": message.photo[-1].file_unique_id
        })
    
    if batch:
        files_db.insert_many(batch)

@app.on_callback_query()
async def callback_handler(client, callback):
    data = callback.data
    
    if data.startswith("file_"):
        file_id = data.replace("file_", "")
        await callback.message.reply_document(file_id)
        await callback.answer("✅ Sent!", show_alert=True)
    
    elif data.startswith("sendall_"):
        parts = data.replace("sendall_", "").split("_")
        query = "_".join(parts[:-1])
        page = int(parts[-1])
        
        limit = 10
        skip = (page - 1) * limit
        results = list(files_db.find(
            {"$text": {"$search": query}},
            {"file_id": 1, "file_name": 1, "file_type": 1}
        ).skip(skip).limit(limit))
        
        if results:
            media = []
            for r in results:
                media.append(InputMediaDocument(r["file_id"]))
            
            try:
                await callback.message.reply_media_group(media)
                await callback.answer("✅ All files sent!", show_alert=True)
            except:
                for r in results:
                    await callback.message.reply_document(r["file_id"])
                await callback.answer("Sent individually", show_alert=True)

print("🤖 Starting bot...")
app.run()
