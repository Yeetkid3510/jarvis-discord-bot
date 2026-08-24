# Jarvis Discord Bot

A simple Discord bot built with `discord.py` and the official Google Gemini API.

It provides a `/jarvis` slash command that accepts a question. It answers the
special `9+10` question with the requested response and sends all other
questions to Gemini Flash with Jarvis's personality.

## Run

```bash
python main.py
```

The bot reads these secrets from environment variables. Never place the keys
directly in `main.py`.

```bash
export DISCORD_TOKEN="your-bot-token"
export GEMINI_API_KEY="your-gemini-api-key"
python main.py
```