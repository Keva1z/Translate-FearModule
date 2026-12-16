# Interacting with Telegram Bots

This document describes how to interact with Telegram bots through the client.

## Addressing Bots

When interacting with a bot, prefer its **username** (e.g. `@smartspeech_sber_bot`) instead of relying exclusively on its numeric `CHAT_ID`.

Example:

```python
await client.send_message("@smartspeech_sber_bot", "Hello!")
```

## Why CHAT_ID May Not Work

A bot's numeric `CHAT_ID` (e.g. `5244379085`) does not guarantee that the bot is immediately accessible in a newly established Telegram session.

After logging into a new session, attempting to interact with a bot using only its `CHAT_ID` may fail if the client has not yet resolved or established access to that bot in the current session.

Using the bot's username allows the client to resolve the bot through Telegram.

## Recommended Approach

- Use `@username` when initiating interaction with a bot.
- Do not assume a previously known `CHAT_ID` is sufficient in a new session.
- Use numeric IDs when they are already resolved and available in the current session.
- Handle resolution and messaging errors instead of assuming the bot is accessible.

**Rule of thumb:** Use a bot's username for initial interaction, especially after starting a new Telegram session.
