import logging
import os

import discord
from openai import AsyncOpenAI
from discord import app_commands
from discord.ext import commands


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("jarvis")

SPECIAL_QUESTION_RESPONSE = (
    "The answer is 19, Mr. Stark. <:Smirk:1524223011790655598>"
)
FAILURE_RESPONSE = "My systems appear to be experiencing a minor malfunction, Mr. Stark."
OPENROUTER_MODEL = "openrouter/free"
SMIRK_EMOJI = "<:Smirk:1524223011790655598>"
JARVIS_PERSONALITY = (
    "You are Jarvis, a calm, highly intelligent, polished, slightly sarcastic, "
    "and helpful assistant. Keep responses fairly short. Occasionally address "
    f"the user as 'Mr. Stark' and use {SMIRK_EMOJI} when appropriate."
)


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


async def ask_jarvis(system_prompt: str, user_prompt: str, max_tokens: int = 180) -> str:
    try:
        completion = await ai_client.chat.completions.create(
            model=OPENROUTER_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=max_tokens,
            temperature=0.7,
        )
        response = completion.choices[0].message.content
        if not response:
            raise RuntimeError(
                "OpenRouter returned HTTP 200 but an empty message.content response."
            )
        return response.strip()
    except Exception:
        logger.exception("OpenRouter request failed")
        raise


@bot.tree.command(name="jarvis", description="Ask Jarvis a question.")
@app_commands.describe(question="Your question for Jarvis")
async def jarvis(interaction: discord.Interaction, question: str) -> None:
    await interaction.response.defer()
    normalized_question = question.strip().casefold()

    if normalized_question in {"9+10", "what's 9+10"}:
        await interaction.followup.send(SPECIAL_QUESTION_RESPONSE)
        return

    try:
        response = await ask_jarvis(JARVIS_PERSONALITY, question)
    except Exception:
        response = FAILURE_RESPONSE

    await interaction.followup.send(response[:2000])


@bot.tree.command(name="jarvis_give", description="Give an item to a Discord user.")
@app_commands.describe(
    user="The user receiving the item",
    item="The item to give",
)
async def jarvis_give(
    interaction: discord.Interaction,
    user: discord.User,
    item: str,
) -> None:
    response = (
        f"Certainly, Mr. Stark. {user.mention} has received {item}. "
        f"{SMIRK_EMOJI}"
    )
    await interaction.response.send_message(response)


@bot.tree.command(name="jarvis_hug", description="Give a Discord user a hug.")
@app_commands.describe(user="The user receiving the hug")
async def jarvis_hug(
    interaction: discord.Interaction,
    user: discord.User,
) -> None:
    response = (
        f"Very well, sir. {interaction.user.mention} has given "
        f"{user.mention} a hug."
    )
    await interaction.response.send_message(response)


@bot.tree.command(name="jarvis_roast", description="Give a user a playful roast.")
@app_commands.describe(user="The user receiving the roast")
async def jarvis_roast(
    interaction: discord.Interaction,
    user: discord.User,
) -> None:
    await interaction.response.defer()
    roast_prompt = (
        "Write one short, funny, playful roast for a Discord user. Keep it "
        "lighthearted, non-hateful, and safe for work. Do not use slurs, threats, "
        "protected-class insults, or comments about serious personal attributes. "
        "Do not include a username or user mention; the bot will add the mention."
    )
    try:
        roast = await ask_jarvis(JARVIS_PERSONALITY, roast_prompt, max_tokens=90)
        response = f"{user.mention}, {roast}"
    except Exception:
        response = FAILURE_RESPONSE
    await interaction.followup.send(response[:2000])


@bot.tree.command(
    name="jarvis_compliment",
    description="Give a Discord user a Jarvis-style compliment.",
)
@app_commands.describe(user="The user receiving the compliment")
async def jarvis_compliment(
    interaction: discord.Interaction,
    user: discord.User,
) -> None:
    await interaction.response.defer()
    compliment_prompt = (
        "Write one short, polished Jarvis-style compliment for a Discord user. "
        "Make it sincere, clever, and helpful without being romantic or overly "
        "personal. Do not include a username or user mention; the bot will add it."
    )
    try:
        compliment = await ask_jarvis(
            JARVIS_PERSONALITY,
            compliment_prompt,
        )
        response = f"{user.mention}, {compliment}"
    except Exception:
        response = FAILURE_RESPONSE
    await interaction.followup.send(response[:2000])


@bot.tree.command(name="jarvis_smirk", description="Send Jarvis's signature smirk.")
@app_commands.describe(user="The user receiving the smirk")
async def jarvis_smirk(
    interaction: discord.Interaction,
    user: discord.User,
) -> None:
    response = f"An interesting choice, sir. {user.mention} {SMIRK_EMOJI}"
    await interaction.response.send_message(response)


token = os.getenv("DISCORD_TOKEN")
if not token:
    raise RuntimeError("DISCORD_TOKEN environment variable is not set.")

bot.run(token)
