import nextcord
from nextcord.ext import commands
import aiohttp
import threading
from flask import Flask
from PIL import Image, ImageSequence
import io

# =========================
# FLASK KEEP ALIVE SERVER
# =========================
app = Flask(__name__)

@app.route("/")
def home():
    return "Bot is alive!"

def run_flask():
    app.run(host="0.0.0.0", port=8080)

threading.Thread(target=run_flask).start()

# =========================
# DISCORD BOT SETUP
# =========================
intents = nextcord.Intents.default()
bot = commands.Bot(intents=intents)

@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user}")

# =========================
# GIF COMPRESSION FUNCTION
# =========================
def compress_gif(gif_bytes):
    img = Image.open(io.BytesIO(gif_bytes))
    frames = [frame.copy() for frame in ImageSequence.Iterator(img)]

    scale = 1.0
    while scale >= 0.3:
        output = io.BytesIO()

        resized_frames = [
            frame.resize(
                (int(img.width * scale), int(img.height * scale)),
                Image.LANCZOS
            ).convert("P", palette=Image.ADAPTIVE, colors=128)
            for frame in frames
        ]

        resized_frames[0].save(
            output,
            format="GIF",
            save_all=True,
            append_images=resized_frames[1:],
            loop=0,
            optimize=True,
            duration=img.info.get("duration", 50)
        )

        if output.tell() <= 256 * 1024:
            return output.getvalue()

        scale -= 0.1

    return output.getvalue()

# =========================
# SLASH COMMAND
# =========================
@bot.slash_command(description="Add a GIF as a server emoji (auto-compressed)")
async def addemoji(
    interaction: nextcord.Interaction,
    name: str,
    gif_url: str = None,
    file: nextcord.Attachment = None
):
    await interaction.response.defer(ephemeral=True)

    if not gif_url and not file:
        await interaction.followup.send(
            "❌ Provide a GIF link or upload a GIF file."
        )
        return

    try:
        url = gif_url if gif_url else file.url

        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status != 200:
                    await interaction.followup.send("❌ Failed to fetch GIF.")
                    return
                data = await resp.read()

        if len(data) > 256 * 1024:
            data = compress_gif(data)

        if len(data) > 256 * 1024:
            await interaction.followup.send(
                "❌ GIF still too large. Try a shorter one."
            )
            return

        emoji = await interaction.guild.create_custom_emoji(
            name=name,
            image=data
        )

        await interaction.followup.send(
            f"✅ Emoji added successfully! {emoji}"
        )

    except nextcord.Forbidden:
        await interaction.followup.send(
            "❌ I need **Manage Emojis and Stickers** permission."
        )
    except Exception as e:
        await interaction.followup.send(
            f"❌ Error: `{e}`"
        )

# =========================
# RUN BOT
# =========================
bot.run("YOUR_BOT_TOKEN")
