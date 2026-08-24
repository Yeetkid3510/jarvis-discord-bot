# Jarvis Discord Bot

A simple Discord bot built with `discord.py` and OpenRouter AI.

It provides a `/jarvis` slash command that accepts a question. It answers the
special `9+10` question with the requested response and sends all other
questions to OpenRouter's `openrouter/free` model with Jarvis's personality.

## Run

```bash
python main.py
```

The bot reads these secrets from environment variables. Never place either key
directly in `main.py`.

```bash
export DISCORD_TOKEN="your-bot-token"
export OPENROUTER_API_KEY="your-openrouter-api-key"
python main.py
```