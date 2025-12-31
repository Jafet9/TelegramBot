import logging
from datetime import timedelta
from collections import defaultdict

from telegram import ( # type: ignore
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ChatPermissions
)
from telegram.ext import (
    ApplicationBuilder,
    ContextTypes,
    CommandHandler,
    MessageHandler,
    filters
)

from better_profanity import profanity
from nudenet import NudeDetector

# ================= CONFIGURACIÓN =================

OWNER_ID = 123456789  # ← CAMBIA ESTO POR TU ID DE TELEGRAM
detector = NudeDetector()
profanity.load_censor_words()

advertencias = defaultdict(int)

# LINKS
LINKS_TEXTO = (
    "🎬 *Canal de películas en español latino*\n"
    "https://t.me/+GFIUF8jfMqI3ODQx\n\n"
    "🚀 *Impulsar canal películas (Telegram Premium)*\n"
    "https://t.me/boost?c=1814589053\n\n"
    "📺 *Canal de series y telenovelas*\n"
    "https://t.me/+5Mv-RY1SJ7liZjEx\n\n"
    "🚀 *Impulsar canal series (Telegram Premium)*\n"
    "https://t.me/boost?c=2600277421\n\n"
    "👥 *Grupo*\n"
    "https://t.me/+nCWJvqE928Y4ZmMx\n\n"
    "🚀 *Impulsar grupo (Telegram Premium)*\n"
    "https://t.me/boost?c=1815615906"
)

# ================= BOTONES =================

def botones_principales():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎬 Canal Películas", url="https://t.me/+GFIUF8jfMqI3ODQx")],
        [InlineKeyboardButton("📺 Canal Series", url="https://t.me/+5Mv-RY1SJ7liZjEx")],
        [InlineKeyboardButton("👥 Grupo", url="https://t.me/+nCWJvqE928Y4ZmMx")],
        [InlineKeyboardButton("🚀 Impulsar Películas", url="https://t.me/boost?c=1814589053")],
        [InlineKeyboardButton("🚀 Impulsar Series", url="https://t.me/boost?c=2600277421")],
        [InlineKeyboardButton("🚀 Impulsar Grupo", url="https://t.me/boost?c=1815615906")]
    ])

# ================= COMANDOS =================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 *Bienvenido*\n\nEstos son mis canales y grupo:",
        parse_mode="Markdown",
        reply_markup=botones_principales()
    )

async def comando_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "ℹ️ *Información de sanciones*\n\n"
        "• Insultos → silencio 7 días\n"
        "• Porno → silencio 7 días\n"
        "• Promoción → 3 advertencias → silencio\n"
        "• Reincidencia → expulsión",
        parse_mode="Markdown"
    )

async def comando_canales(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(LINKS_TEXTO, parse_mode="Markdown")

async def comando_boost_canales(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🚀 *Impulsa mis canales con Telegram Premium*\n\n"
        "Películas:\nhttps://t.me/boost?c=1814589053\n\n"
        "Series:\nhttps://t.me/boost?c=2600277421",
        parse_mode="Markdown"
    )

async def comando_grupo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👥 *Únete al grupo*\nhttps://t.me/+nCWJvqE928Y4ZmMx",
        parse_mode="Markdown"
    )

async def comando_boost_grupo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🚀 *Impulsa el grupo con Telegram Premium*\n"
        "https://t.me/boost?c=1815615906",
        parse_mode="Markdown"
    )

# ================= MODERACIÓN =================

async def revisar_texto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    user = update.effective_user
    chat = update.effective_chat

    if user.id == OWNER_ID:
        return

    texto = msg.text.lower()

    # Insultos
    if profanity.contains_profanity(texto):
        await msg.delete()
        await castigar(chat.id, user.id, context, "Lenguaje ofensivo")
        return

    # Promoción (links)
    if "http://" in texto or "https://" in texto:
        advertencias[user.id] += 1
        await msg.delete()

        if advertencias[user.id] >= 3:
            await castigar(chat.id, user.id, context, "Promoción repetida")
        else:
            await context.bot.send_message(
                chat.id,
                f"⚠️ @{user.username}\n"
                f"Promoción no permitida\n"
                f"Advertencia {advertencias[user.id]}/3"
            )

    # Peticiones obligatorias
    if "película" in texto or "serie" in texto:
        if "#petición" not in texto:
            await msg.delete()

async def revisar_imagen(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    chat = update.effective_chat

    if user.id == OWNER_ID:
        return

    photo = update.message.photo[-1]
    file = await photo.get_file()
    ruta = "temp.jpg"
    await file.download_to_drive(ruta)

    resultado = detector.detect(ruta)

    if resultado:
        await update.message.delete()
        await castigar(chat.id, user.id, context, "Contenido pornográfico")

# ================= CASTIGO =================

async def castigar(chat_id, user_id, context, motivo):
    await context.bot.send_message(
        chat_id,
        f"🚫 *Sanción aplicada*\n\n"
        f"Motivo: {motivo}\n"
        f"Sanción: 7 días sin escribir",
        parse_mode="Markdown"
    )

    await context.bot.restrict_chat_member(
        chat_id,
        user_id,
        permissions=ChatPermissions(can_send_messages=False),
        until_date=timedelta(days=7)
    )

# ================= MAIN =================

def main():
    import os
    TOKEN = os.getenv("TOKEN")

    logging.basicConfig(level=logging.INFO)

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("info", comando_info))
    app.add_handler(CommandHandler("canales", comando_canales))
    app.add_handler(CommandHandler("boostcanales", comando_boost_canales))
    app.add_handler(CommandHandler("grupo", comando_grupo))
    app.add_handler(CommandHandler("boostgrupo", comando_boost_grupo))

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, revisar_texto))
    app.add_handler(MessageHandler(filters.PHOTO, revisar_imagen))

    app.run_polling()

if __name__ == "__main__":
    main()
