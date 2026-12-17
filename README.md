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

## Follow up on a Discord message

Use `/jarvis_followup` with a message link, or paste a message ID from the current channel. Only `message_link` is required. You can add an instruction and choose Natural, Brief, Detailed, Witty, or Supportive.

The slash command posts immediately by default. Set `preview` to `True` to review a private draft first. For a shortcut, open a message's **Apps** menu and choose **Follow up with JARVIS**. That shortcut always starts with a private draft. You can post the reply, try again, or cancel. Drafts expire after three minutes of inactivity.

JARVIS sends the selected text and up to three earlier messages in its direct reply chain to Gemini. It stays within that channel and doesn't download attachments. You and JARVIS both need permission to view the channel, read message history, and reply. Generated replies have mentions disabled.

## Tests

With the project's Python dependencies installed, run `python -m unittest discover -s tests`. The follow-up tests use simulated Discord interactions and Gemini responses.
