import os
import asyncio
from pathlib import Path
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
from yt_dlp import YoutubeDL

# ====== CONFIG ======
BOT_TOKEN = "8548114461:AAHPh6ko0lx2iP4uXEiKoZ_mRZv9-UU7_vw"  # @BotFather se lo
DOWNLOAD_FOLDER = "downloads"
MAX_SIZE_MB = 1900  # Telegram free bot se max ~1.9GB safe

# Folder banao agar nahi hai
Path(DOWNLOAD_FOLDER).mkdir(exist_ok=True)

# yt-dlp options – sab kuch download karega (YouTube, Insta, TikTok, Twitter, etc.)
ydl_opts = {
    'format': 'best[height<=720][ext=mp4]/best',  # 720p tak best quality
    'outtmpl': f'{DOWNLOAD_FOLDER}/%(title)s.%(ext)s',
    'noplaylist': True,
    'quiet': False,
    'merge_output_format': 'mp4',
    'postprocessors': [{
        'key': 'FFmpegMetadata',
    }],
}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Namaste! Video Uploader Bot\n\n"
        "Mujhe ek .txt file bhejo jisme har line pe ek video link ho.\n"
        "Main sab videos download karke yahan upload kar dunga!\n\n"
        "Example links.txt:\n"
        "https://youtu.be/abc123\n"
        "https://www.instagram.com/reel/C123/\n"
        "https://vm.tiktok.com/xyz789/\n"
        "https://example.com/direct.mp4"
    )

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    doc = message.document

    if not doc.file_name.lower().endswith('.txt'):
        await message.reply_text("Sirf .txt file bhejo bhai")
        return

    await message.reply_text("File mila! Links padh raha hoon...")

    # Download .txt file
    file = await doc.get_file()
    txt_path = f"temp_{doc.file_id}.txt"
    await file.download_to_drive(txt_path)

    # Read links
    with open(txt_path, 'r', encoding='utf-8') as f:
        links = [line.strip() for line in f if line.strip() and line.startswith('http')]

    os.remove(txt_path)  # cleanup

    if not links:
        await message.reply_text("Koi valid link nahi mila .txt file mein")
        return

    await message.reply_text(f"{len(links)} links mile. Download + upload shuru kar raha hoon...")

    for i, url in enumerate(links, 1):
        status_msg = await message.reply_text(f"[{i}/{len(links)}] Downloading...\n{url}")

        try:
            # Download video using yt-dlp
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, lambda: YoutubeDL(ydl_opts).download([url]))

            # Find downloaded file
            downloaded_files = os.listdir(DOWNLOAD_FOLDER)
            video_path = None
            for f in downloaded_files:
                if f.endswith(('.mp4', '.mkv', '.webm')):
                    video_path = os.path.join(DOWNLOAD_FOLDER, f)
                    break

            if not video_path or os.path.getsize(video_path) > MAX_SIZE_MB * 1024 * 1024:
                await status_msg.edit_text(f"Video bahut bada hai ya download fail: {url}")
                # Clean up
                if video_path:
                    os.remove(video_path)
                continue

            # Upload to Telegram
            await status_msg.edit_text(f"[{i}/{len(links)}] Uploading... {Path(video_path).name}")
            with open(video_path, 'rb') as video_file:
                await message.reply_video(
                    video=video_file,
                    caption=f"Video {i}: {url}",
                    supports_streaming=True
                )

            await status_msg.edit_text(f"Uploaded! {i/{len(links)}")
            os.remove(video_path)  # cleanup after upload

        except Exception as e:
            await status_msg.edit_text(f"Error: {url}\n{str(e)}")
            # cleanup any partial file
            for f in os.listdir(DOWNLOAD_FOLDER):
                try:
                    os.remove(os.path.join(DOWNLOAD_FOLDER, f))
                except:
                    pass

    await message.reply_text("Sab videos upload ho gaye!")

def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.Document.TEXT, handle_document))

    print("Bot chal raha hai...")
    app.run_polling()

if __name__ == '__main__':
    main()