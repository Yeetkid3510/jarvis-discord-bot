import os

import discord
from openai import AsyncOpenAI
from discord import app_commands
from discord.ext import commands


SPECIAL_QUESTION_RESPONSE = (
    "The answer is 19, Mr. Stark. <:Smirk:1524223011790655598>"
)
FAILURE_RESPONSE = "My systems appear to be experiencing a minor malfunction, Mr. Stark."
OPENROUTER_MODEL = "openrouter/free"
SMIRK_EMOJI = "<:Smirk:1524223011790655598>"


class JarvisBot(commands.Bot):
    def __init__(self) -> None:
        super().__init__(command_prefix="!", intents=discord.Intents.default())

    async def setup_hook(self) -> None:
        await self.tree.sync()


bot = JarvisBot()
openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
if not openrouter_api_key:
    raise RuntimeError("OPENROUTER_API_KEY environment variable is not set.")

ai_client = AsyncOpenAI(
    api_key=openrouter_api_key,
    base_url="https://openrouter.ai/api/v1",
)


@bot.tree.command(name="jarvis", description="Ask Jarvis a question.")
@app_commands.describe(question="Your question for Jarvis")
async def jarvis(interaction: discord.Interaction, question: str) -> None:
    normalized_question = question.strip().casefold()

    if normalized_question in {"9+10", "what's 9+10"}:
        await interaction.response.send_message(SPECIAL_QUESTION_RESPONSE)
        return

    await interaction.response.defer()

    try:
        completion = await ai_client.chat.completions.create(
            model=OPENROUTER_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are Jarvis, a calm, highly intelligent, polished, "
                        "slightly sarcastic, and helpful assistant. Keep responses "
                        "fairly short. Occasionally address the user as 'Mr. Stark'. "
                        f"Occasionally use this Discord emoji when appropriate: {SMIRK_EMOJI}"
                    ),
                },
                {"role": "user", "content": question},
            ],
            max_tokens=180,
            temperature=0.7,
        )
        response = completion.choices[0].message.content
        if not response:
            raise RuntimeError("OpenRouter returned an empty response.")
    except Exception:
        response = FAILURE_RESPONSE

    await interaction.followup.send(response[:2000])


token = os.getenv("DISCORD_TOKEN")
if not token:
    raise RuntimeError("DISCORD_TOKEN environment variable is not set.")

bot.run(token)
