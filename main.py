import logging
import os
import traceback

import discord
from google import genai
from google.genai import types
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
GEMINI_MODEL = "gemini-3.6-flash"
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
gemini_api_key = os.getenv("GEMINI_API_KEY")
if not gemini_api_key:
    raise RuntimeError("GEMINI_API_KEY environment variable is not set.")

gemini_client = genai.Client(api_key=gemini_api_key)


async def ask_jarvis(
    system_prompt: str,
    user_prompt: str,
    max_tokens: int = 180,
    command_name: str = "jarvis",
) -> str:
    try:
        print(f"{command_name}: calling Gemini")
        response = await gemini_client.aio.models.generate_content(
            model=GEMINI_MODEL,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                max_output_tokens=max_tokens,
                temperature=0.7,
            ),
        )
        print(f"{command_name}: Gemini returned")
        if not response.text:
            raise RuntimeError(
                "Gemini returned an empty response."
            )
        return response.text.strip()
    except Exception:
        logger.exception("Gemini API request failed")
        raise


async def send_command_failure(
    interaction: discord.Interaction,
    command_name: str,
    error: Exception,
) -> None:
    logger.error(
        "Command /%s failed: %s",
        command_name,
        error,
        exc_info=(type(error), error, error.__traceback__),
    )
    if interaction.response.is_done():
        await interaction.followup.send(FAILURE_RESPONSE)
    else:
        await interaction.response.send_message(FAILURE_RESPONSE)


@bot.tree.command(name="jarvis", description="Ask Jarvis a question.")
@app_commands.describe(question="Your question for Jarvis")
async def jarvis(interaction: discord.Interaction, question: str) -> None:
    print("jarvis command received")
    try:
        print("jarvis: before defer")
        await interaction.response.defer()
        print("jarvis: after defer")
        normalized_question = question.strip().casefold()

        if normalized_question in {"9+10", "what's 9+10"}:
            await interaction.followup.send(SPECIAL_QUESTION_RESPONSE)
            return

        response = await ask_jarvis(
            JARVIS_PERSONALITY,
            question,
            command_name="jarvis",
        )
        await interaction.followup.send(response[:2000])
    except Exception as error:
        traceback.print_exc()
        await send_command_failure(interaction, "jarvis", error)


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
    print("jarvis_give command received")
    try:
        response = (
            f"Certainly, Mr. Stark. {user.mention} has received {item}. "
            f"{SMIRK_EMOJI}"
        )
        await interaction.response.send_message(response)
    except Exception as error:
        traceback.print_exc()
        await send_command_failure(interaction, "jarvis_give", error)


@bot.tree.command(name="jarvis_hug", description="Give a Discord user a hug.")
@app_commands.describe(user="The user receiving the hug")
async def jarvis_hug(
    interaction: discord.Interaction,
    user: discord.User,
) -> None:
    print("jarvis_hug command received")
    try:
        response = (
            f"Very well, sir. {interaction.user.mention} has given "
            f"{user.mention} a hug."
        )
        await interaction.response.send_message(response)
    except Exception as error:
        traceback.print_exc()
        await send_command_failure(interaction, "jarvis_hug", error)


@bot.tree.command(name="jarvis_roast", description="Give a user a playful roast.")
@app_commands.describe(user="The user receiving the roast")
async def jarvis_roast(
    interaction: discord.Interaction,
    user: discord.User,
) -> None:
    print("jarvis_roast command received")
    try:
        print("jarvis_roast: before defer")
        await interaction.response.defer()
        print("jarvis_roast: after defer")
        roast_prompt = (
            "Write one short, funny, playful roast for a Discord user. Keep it "
            "lighthearted, non-hateful, and safe for work. Do not use slurs, threats, "
            "protected-class insults, or comments about serious personal attributes. "
            "Do not include a username or user mention; the bot will add the mention."
        )
        roast = await ask_jarvis(
            JARVIS_PERSONALITY,
            roast_prompt,
            max_tokens=90,
            command_name="jarvis_roast",
        )
        response = f"{user.mention}, {roast}"
        await interaction.followup.send(response[:2000])
    except Exception as error:
        traceback.print_exc()
        await send_command_failure(interaction, "jarvis_roast", error)


@bot.tree.command(
    name="jarvis_compliment",
    description="Give a Discord user a Jarvis-style compliment.",
)
@app_commands.describe(user="The user receiving the compliment")
async def jarvis_compliment(
    interaction: discord.Interaction,
    user: discord.User,
) -> None:
    print("jarvis_compliment command received")
    try:
        print("jarvis_compliment: before defer")
        await interaction.response.defer()
        print("jarvis_compliment: after defer")
        compliment_prompt = (
            "Write one short, polished Jarvis-style compliment for a Discord user. "
            "Make it sincere, clever, and helpful without being romantic or overly "
            "personal. Do not include a username or user mention; the bot will add it."
        )
        compliment = await ask_jarvis(
            JARVIS_PERSONALITY,
            compliment_prompt,
            command_name="jarvis_compliment",
        )
        response = f"{user.mention}, {compliment}"
        await interaction.followup.send(response[:2000])
    except Exception as error:
        traceback.print_exc()
        await send_command_failure(interaction, "jarvis_compliment", error)


@bot.tree.command(name="jarvis_smirk", description="Send Jarvis's signature smirk.")
@app_commands.describe(user="The user receiving the smirk")
async def jarvis_smirk(
    interaction: discord.Interaction,
    user: discord.User,
) -> None:
    print("jarvis_smirk command received")
    try:
        response = f"An interesting choice, sir. {user.mention} {SMIRK_EMOJI}"
        await interaction.response.send_message(response)
    except Exception as error:
        traceback.print_exc()
        await send_command_failure(interaction, "jarvis_smirk", error)


token = os.getenv("DISCORD_TOKEN")
if not token:
    raise RuntimeError("DISCORD_TOKEN environment variable is not set.")

bot.run(token)
