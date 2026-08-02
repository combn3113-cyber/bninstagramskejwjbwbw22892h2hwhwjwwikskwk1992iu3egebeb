import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, BotCommand
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackQueryHandler, ContextTypes
import yt_dlp
import re

# ========== CONFIG ==========
BOT_TOKEN = os.environ.get("BOT_TOKEN")  # Render Environment Variable se lega

# ========== LOGGING ==========
logging.basicConfig(level=logging.INFO)

# ========== DOWNLOAD FUNCTION (Only Instagram) ==========
def download_instagram(url, format_type):
    """Sirf Instagram video/audio download karega"""
    output_dir = "downloads"
    os.makedirs(output_dir, exist_ok=True)
    
    ydl_opts = {
        'outtmpl': os.path.join(output_dir, '%(title)s.%(ext)s'),
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,
        'ignoreerrors': True,
        'no_check_certificate': True,
        'prefer_insecure': True,
    }
    
    if format_type == "mp3":
        ydl_opts.update({
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        })
    else:
        ydl_opts['format'] = 'best'
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            
            if format_type == "mp3":
                filename = filename.rsplit('.', 1)[0] + '.mp3'
                
            return filename
    except Exception as e:
        logging.error(f"Download error: {e}")
        return None

# ========== TELEGRAM HANDLERS ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎬 *Welcome to Instagram Downloader Bot!*\n\n"
        "Send me an Instagram Reel or Post link, and I'll download it for you!\n\n"
        "✅ Instagram Reels\n"
        "✅ Instagram Posts\n"
        "✅ Instagram Videos\n"
        "✅ Audio Extraction\n\n"
        "📱 *How to use:*\n"
        "1. Send Instagram link\n"
        "2. Choose quality\n"
        "3. Download complete!\n\n"
        "👇 Tap the menu button below for commands!",
        parse_mode="Markdown"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📖 *Commands:*\n\n"
        "/start - Start the bot\n"
        "/help - Show this help\n"
        "/about - About this bot\n"
        "/cancel - Cancel any operation\n\n"
        "📥 *How to download:*\n"
        "1. Copy Instagram Reel/Post link\n"
        "2. Paste and send to bot\n"
        "3. Choose Video or Audio\n\n"
        "⚠️ *Note:*\n"
        "• Only public Instagram posts work\n"
        "• Private accounts not supported\n"
        "• Max file size: 50MB (Telegram limit)",
        parse_mode="Markdown"
    )

async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 *Instagram Downloader Bot*\n\n"
        "Version: 2.0\n"
        "Developer: Website Developer\n"
        "Language: Python\n\n"
        "🔥 *Features:*\n"
        "• Instagram Reels download\n"
        "• Instagram Posts download\n"
        "• Audio extraction (MP3)\n"
        "• Fast and reliable\n\n"
        "Made with ❤️",
        parse_mode="Markdown"
    )

async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get('url'):
        context.user_data['url'] = None
        await update.message.reply_text("❌ Operation cancelled!")
    else:
        await update.message.reply_text("ℹ️ No active operation to cancel.")

async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    
    # Sirf Instagram links accept karo
    if 'instagram.com' not in url:
        await update.message.reply_text(
            "❌ *Invalid Link!*\n\n"
            "This bot only supports Instagram links.\n"
            "Send an Instagram Reel or Post link.\n\n"
            "✅ Example: https://www.instagram.com/reel/xxx",
            parse_mode="Markdown"
        )
        return
    
    context.user_data['url'] = url
    
    keyboard = [
        [InlineKeyboardButton("📱 Video Download", callback_data="video")],
        [InlineKeyboardButton("🎵 Audio Download (MP3)", callback_data="audio")],
        [InlineKeyboardButton("❌ Cancel", callback_data="cancel")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "📥 *Instagram Download Options:*\n\n"
        "Choose what you want to download 👇",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "cancel":
        await query.edit_message_text("❌ Download cancelled!")
        return
    
    url = context.user_data.get('url')
    if not url:
        await query.edit_message_text("❌ Link expired! Please send again.")
        return
    
    format_type = "video" if query.data == "video" else "mp3"
    display_name = "Video" if format_type == "video" else "MP3 Audio"
    
    await query.edit_message_text(f"⏳ Downloading {display_name}... Please wait ⏳")
    
    # Download
    file_path = download_instagram(url, format_type)
    
    if not file_path or not os.path.exists(file_path):
        await query.edit_message_text(
            "❌ *Download Failed!*\n\n"
            "Possible reasons:\n"
            "• Video is private or deleted\n"
            "• Instagram requires login\n"
            "• File too large (>50MB)\n"
            "• Try a different post\n\n"
            "🔄 Send another Instagram link!",
            parse_mode="Markdown"
        )
        return
    
    # Check file size
    try:
        file_size = os.path.getsize(file_path) / (1024 * 1024)
        if file_size > 50:
            await query.edit_message_text(
                f"❌ *File Too Large!*\n\n"
                f"Size: {file_size:.1f}MB\n"
                f"Telegram limit: 50MB\n\n"
                "Try a different Instagram post!",
                parse_mode="Markdown"
            )
            os.remove(file_path)
            return
            
        # Send file
        with open(file_path, 'rb') as f:
            if format_type == "mp3":
                await query.message.reply_audio(
                    f, 
                    caption="🎵 *MP3 Downloaded!*\n\n@YourBotUsername",
                    parse_mode="Markdown"
                )
            else:
                await query.message.reply_video(
                    f, 
                    caption="🎬 *Video Downloaded!*\n\n@BLOODYNIGHTMODMENU",
                    parse_mode="Markdown"
                )
        
        os.remove(file_path)
        await query.edit_message_text("✅ *Download Complete!* 🎉\n\nSend another Instagram link!",
                                     parse_mode="Markdown")
        
    except Exception as e:
        await query.edit_message_text(f"❌ Error: {str(e)}")
        if os.path.exists(file_path):
            os.remove(file_path)

# ========== MENU BUTTON SETUP ==========
async def setup_commands(app):
    """Bot ke menu button mein commands set karo"""
    commands = [
        BotCommand("start", "Start the bot"),
        BotCommand("help", "Show all commands"),
        BotCommand("about", "About this bot"),
        BotCommand("cancel", "Cancel current operation"),
    ]
    await app.bot.set_my_commands(commands)
    print("✅ Menu button commands set!")

# ========== MAIN ==========
def main():
    if not BOT_TOKEN:
        print("❌ BOT_TOKEN not set! Add it in Render environment variables.")
        return
    
    os.makedirs("downloads", exist_ok=True)
    
    app = Application.builder().token(BOT_TOKEN).build()
    
    # Add handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("about", about_command))
    app.add_handler(CommandHandler("cancel", cancel_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_link))
    app.add_handler(CallbackQueryHandler(button_callback))
    
    # Menu button setup
    app.post_init = setup_commands
    
    print("🤖 Instagram Downloader Bot is running!")
    print("✅ Only Instagram supported")
    print("✅ Menu button with commands available")
    app.run_polling()

if __name__ == "__main__":
    main()