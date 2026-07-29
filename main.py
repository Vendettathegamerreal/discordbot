import os
import urllib.parse
import discord
from discord.ext import commands
from google import genai
from dotenv import load_dotenv
import requests
import io

# Load API credentials from .env file
load_dotenv()
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Initialize Gemini Client for text chat
client = genai.Client(api_key=GEMINI_API_KEY)

# Discord Bot Setup
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user.name} ({bot.user.id})")
    print("---------------------------------------")
    print("Bot is ready!")
    print("---------------------------------------")


# --- Text Chat Handler (Mentions) ---
@bot.event
async def on_message(message):
    # Prevent bot from answering its own messages
    if message.author == bot.user:
        return

    # Reply to text prompts when @mentioned
    if bot.user.mentioned_in(message):
        clean_content = message.content.replace(f"<@{bot.user.id}>", "").strip()

        async with message.channel.typing():
            try:
                # Text generation with Gemini 2.5 Flash
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=clean_content
                )

                reply_text = response.text

                # Handle Discord's 2000-character limit
                if len(reply_text) <= 2000:
                    await message.reply(reply_text)
                else:
                    for chunk in [reply_text[i:i+1900] for i in range(0, len(reply_text), 1900)]:
                        await message.reply(chunk)

            except Exception as e:
                print(f"Error in text response: {e}")
                await message.reply("Sorry, I ran into an error generating a text response.")

    # Process command prefixes (like !imagine)
    await bot.process_commands(message)

@bot.command(name="video")
async def video(ctx, *, prompt: str = None):
    """Generates a video clip using Pollinations.ai."""
    if not prompt:
        await ctx.send("Please provide a prompt! Example: `!video A futuristic drone shot over a neon city`.")
        return

    status_msg = await ctx.send(f"🎬 {ctx.author.mention} is generating video for: *'{prompt}'*...")

    async with ctx.typing():
        try:
            # 1. URL-encode the user prompt
            encoded_prompt = urllib.parse.quote(prompt)

            # 2. Pollinations Video Endpoint
            # Note: You can pass parameters like width, height, or model
            video_url = f"https://gen.pollinations.ai/video/{encoded_prompt}?width=512&height=512"

            # 3. Fetch the generated video stream (GET request)
            response = requests.get(video_url, timeout=120)

            if response.status_code == 200:
                # Convert raw video bytes into a Discord File object
                video_stream = io.BytesIO(response.content)
                discord_file = discord.File(video_stream, filename="generated.mp4")

                await status_msg.delete()
                await ctx.send(
                    content=f"🎥 **{ctx.author.mention}'s generated video for:** *'{prompt}'*",
                    file=discord_file
                )
            else:
                await status_msg.delete()
                await ctx.send("Failed to retrieve video from Pollinations API.")

        except Exception as e:
            if status_msg:
                await status_msg.delete()
            print(f"Error generating video: {e}")
            await ctx.send("Sorry, I encountered an error while generating your video.")


# --- Free Image Generation Command (Pollinations API) ---
@bot.command(name="generate")
async def imagine(ctx, *, prompt: str = None):
    """Generates a free image using Pollinations.ai."""
    if not prompt:
        await ctx.send(f"{ctx.author.mention} Please provide a prompt! Example: `!generate a cyberpunk alley at night`.")
        return

    status_msg = await ctx.send(f"🎨 {ctx.author.mention} is generating image for: *'{prompt}'*...")

    try:
        # Encode user prompt safely for the image URL
        encoded_prompt = urllib.parse.quote(prompt)
        image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=1024&nologo=true"

        # Build Discord Embed to present the image nicely
        embed = discord.Embed(
            title="Generated Image",
            description=f"**Prompt:** {prompt}",
            color=discord.Color.blue()
        )
        embed.set_image(url=image_url)
        embed.set_footer(text=f"Requested by {ctx.author.name}")

        await status_msg.delete()
        await ctx.send(content=f"{ctx.author.mention}", embed=embed)

    except Exception as e:
        if status_msg:
            await status_msg.delete()
        print(f"Error generating image: {e}")
        await ctx.send("Sorry, I encountered an error while generating your image.")



if __name__ == "__main__":
    bot.run(DISCORD_TOKEN)