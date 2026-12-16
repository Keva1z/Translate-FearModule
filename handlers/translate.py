import asyncio

from fearModule import ClientType, Command, Module
from pyrogram import Client, filters, raw
from pyrogram.enums import ParseMode
from pyrogram.errors import PeerIdInvalid
from pyrogram.handlers import EditedMessageHandler, MessageHandler
from pyrogram.types import Message

TRANSLATE_BOT = 5244379085
AUTOTRANSLATE: bool = True

EDIT_WAIT_LIST: dict[int, asyncio.Event] = {}


def _format_translation(text: str, *, title: bool = False) -> str:
    prefix = "**Автоперевод:\n" if title else ""
    return f"{prefix}> {text}"

async def mark_media_read(client: Client, message: Message) -> None:
    await client.invoke(
        raw.functions.messages.ReadMessageContents(
            id=[message.id],
        )
    )

async def wait_message_edited(
    chat_id: int,
    message: Message | None,
    client: Client,
    timeout: float = 120.0,
) -> Message | None:
    if not message or not message.text:
        return None

    event = asyncio.Event()
    EDIT_WAIT_LIST[message.id] = event

    try:
        await asyncio.wait_for(event.wait(), timeout=timeout)
        return await client.get_messages(chat_id, message.id)
    except TimeoutError:
        return None
    finally:
        EDIT_WAIT_LIST.pop(message.id, None)


async def _edit_handler(client: Client, message: Message) -> None:
    event = EDIT_WAIT_LIST.get(message.id)

    if event:
        event.set()


async def _send_translation(
    client: Client,
    message: Message,
    *,
    is_voice: bool,
    edit_caption: bool = False,
    title: bool = False,
) -> None:
    client = Module.castUser(client)
    media = message.voice if is_voice else message.video_note

    if (not media) or (not message.chat) or (not message.chat.id):
        return

    try:
        if is_voice:
            wait_message = await client.send_voice_wait(
                TRANSLATE_BOT,
                media.file_id,
                TRANSLATE_BOT,
                True,
            )
        else:
            wait_message = await client.send_videonote_wait(
                TRANSLATE_BOT,
                media.file_id,
                TRANSLATE_BOT,
                True,
            )
    except PeerIdInvalid:
        error = "Не удалось сделать перевод. Отправьте любое сообщение @smartspeech_sber_bot"
        if edit_caption:
            await message.edit_caption(error, parse_mode=ParseMode.MARKDOWN)
        else:
            await message.reply(error, parse_mode=ParseMode.MARKDOWN)
        return

    wait_message = await wait_message_edited(
        message.chat.id,
        wait_message,
        client,
    )

    if not wait_message or not wait_message.text:
        return

    if "Наблюдаем повышенную активность пользователей." in wait_message.text:
        error = "Не удалось сделать перевод. Бот загружен."
        if edit_caption:
            await message.edit_caption(error, parse_mode=ParseMode.MARKDOWN)
        else:
            await message.reply(error, parse_mode=ParseMode.MARKDOWN)
        return

    text = _format_translation(wait_message.text, title=title)

    try:
        if edit_caption:
            await message.edit_caption(text, parse_mode=ParseMode.MARKDOWN)
        else:
            await message.reply(text, parse_mode=ParseMode.MARKDOWN)
    finally:
        await wait_message.delete()


async def _autotranslate_handler(client: Client, message: Message) -> None:
    if not AUTOTRANSLATE:
        return

    client = Module.castUser(client)

    if not message.chat:
        return

    if message.voice:
        await _send_translation(
            client,
            message,
            is_voice=True,
            edit_caption=True,
            title=True,
        )
    elif message.video_note:
        await _send_translation(
            client,
            message,
            is_voice=False,
            title=True,
        )


async def _autotranslate_toggle_handler(
    client: Client,
    message: Message,
) -> None:
    global AUTOTRANSLATE

    previous = AUTOTRANSLATE
    AUTOTRANSLATE = not AUTOTRANSLATE

    start = "✅" if previous else "❌"
    end = "✅" if AUTOTRANSLATE else "❌"

    await message.edit(f"Переключен автоперевод: {start} -> {end}")


async def translate_handler(client: Client, message: Message) -> None:
    client = Module.castUser(client)

    if not message.chat or not message.reply_to_message or not client.me:
        return

    reply = message.reply_to_message

    if reply.voice or reply.video_note:
        await mark_media_read(client, reply)

    if reply.voice:
        if not reply.from_user:
            return

        await message.delete()

        await _send_translation(
            client,
            reply,
            is_voice=True,
            edit_caption=reply.from_user.id == client.me.id,
        )

    elif reply.video_note:
        await message.delete()

        await _send_translation(
            client,
            reply,
            is_voice=False,
        )


command = Command(
    "t",
    ".",
    "Расшифровать кружок/голосовое",
    ClientType.USER,
)

command_at = Command(
    "at",
    ".",
    "Вкл/Выкл автоперевод голосовых",
    ClientType.USER,
)


command_handler = MessageHandler(
    translate_handler,
    command.filter & filters.me,
)

edit_handler = EditedMessageHandler(
    _edit_handler,
    filters.chat(TRANSLATE_BOT),
)

command_at_handler = MessageHandler(
    _autotranslate_toggle_handler,
    command_at.filter & filters.me,
)

autotranslate_handler = MessageHandler(
    _autotranslate_handler,
    (filters.voice | filters.video_note) & filters.me,
)


command.add_handler(command_handler)
command.add_handler(edit_handler)

command_at.add_handler(command_at_handler)
command_at.add_handler(autotranslate_handler)
