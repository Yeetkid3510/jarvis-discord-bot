# Jarvis Discord Bot

A simple Discord bot built with `discord.py`.

It provides a `/jarvis` slash command that accepts a question. It answers the
special `9+10` question with the requested response and echoes all other
questions using the Mr. Stark response format.

## Run

```bash
python main.py
```

The bot reads its Discord token from the `DISCORD_TOKEN` environment variable.
Never place the token directly in `main.py`.

```bash
export DISCORD_TOKEN="your-bot-token"
python main.py
```