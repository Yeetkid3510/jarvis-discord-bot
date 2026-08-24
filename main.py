import os

import discord
from discord import app_commands
from discord.ext import commands


class JarvisBot(commands.Bot):
    def __init__(self) -> None:
        super().__init__(command_prefix="!", intents=discord.Intents.default())

    async def setup_hook(self) -> None:
        await self.tree.sync()


bot = JarvisBot()


@bot.tree.command(name="jarvis", description="Ask Jarvis a question.")
@app_commands.describe(question="Your question for Jarvis")
async def jarvis(interaction: discord.Interaction, question: str) -> None:
    normalized_question = question.strip().casefold()

    if normalized_question in {"9+10", "what's 9+10"}:
        response = "The answer is 19, Mr. Stark. <:Smirk:1524223011790655598>"
    else:
        response = f"You asked: {question}, Mr. Stark."

    await interaction.response.send_message(response)


token = os.getenv("DISCORD_TOKEN")
if not token:
    raise RuntimeError("DISCORD_TOKEN environment variable is not set.")

bot.run(token)
