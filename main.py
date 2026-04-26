import os
import requests
from telegram import Update
from telegram.ext import *
from fal_client import submit, result

BOT_TOKEN = os.getenv("BOT_TOKEN")
FAL_KEY = os.getenv("FAL_KEY")

os.environ["FAL_KEY"] = FAL_KEY

user_images = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎬 Kirim foto untuk dibuat video AI Kling."
    )

async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    photo = update.message.photo[-1]
    file = await photo.get_file()

    filename = f"{update.effective_user.id}.jpg"
    await file.download_to_drive(filename)

    user_images[update.effective_user.id] = filename

    await update.message.reply_text(
        "✅ Foto diterima!\n\n"
        "Sekarang kirim prompt motion.\n\n"
        "Contoh:\n"
        "cinematic camera movement, wind blowing, slow zoom"
    )

async def prompt_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if user_id not in user_images:
        await update.message.reply_text(
            "Kirim foto terlebih dahulu."
        )
        return

    await update.message.reply_text(
        "⏳ Sedang membuat video..."
    )

    try:
        with open(user_images[user_id], "rb") as f:
            files = {
                "file": f
            }

            upload = requests.post(
                "https://storage.fal.ai/files",
                files=files,
                headers={
                    "Authorization": f"Key {FAL_KEY}"
                }
            ).json()

        image_url = upload["url"]

        handler = submit(
            "fal-ai/kling-video/v1/standard/image-to-video",
            arguments={
                "image_url": image_url,
                "prompt": update.message.text
            }
        )

        output = result(handler.request_id)

        video_url = output["video"]["url"]

        await update.message.reply_video(
            video=video_url
        )

    except Exception as e:
        await update.message.reply_text(
            f"Error: {e}"
        )

app = ApplicationBuilder().token(BOT_TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.PHOTO, photo_handler))
app.add_handler(
    MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        prompt_handler
    )
)

app.run_polling()
