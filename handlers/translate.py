import asyncio
import logging

from fearModule import ClientType, Command, Module
from pyrogram import Client, filters, raw
from pyrogram.enums import ParseMode
from pyrogram.errors import PeerIdInvalid
from pyrogram.errors.rpc_error import RPCError
from pyrogram.handlers import EditedMessageHandler, MessageHandler
from pyrogram.types import Message

logger = logging.getLogger(__name__)

TRANSLATE_BOT = "@smartspeech_sber_bot"
AUTOTRANSLATE: bool = True
OVERSIZED_AUDIO_ERROR = (
    "Слишком большое аудио: Сейчас мы поддерживаем только 9MB. "
    "Мы скоро увеличим этот лимит."
)

EDIT_WAIT_LIST: dict[tuple[int, int], asyncio.Event] = {}
TRANSLATION_LOCK = asyncio.Lock()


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
    if not message.chat or not message.chat.id:
        return None

    chat_id = message.chat.id
    key = (chat_id, message.id)
    EDIT_WAIT_LIST[key] = event

    try:
        latest_message = await client.get_messages(chat_id, message.id)
        if latest_message and latest_message.text != message.text:
            logger.debug("Translation response was edited before waiter registration")
            return latest_message

        await asyncio.wait_for(event.wait(), timeout=timeout)
        return await client.get_messages(chat_id, message.id)
    except TimeoutError:
        logger.warning(
            "Timed out waiting for translation message edit: chat_id=%s message_id=%s",
            chat_id,
            message.id,
        )
        return None
    finally:
        EDIT_WAIT_LIST.pop(key, None)


async def _edit_handler(client: Client, message: Message) -> None:
    if not message.chat:
        return

    event = EDIT_WAIT_LIST.get((message.chat.id, message.id))
    if event:
        logger.debug(
            "Received translation edit: chat_id=%s message_id=%s",
            message.chat.id,
            message.id,
        )
        event.set()


async def _send_translation(
    client: Client,
    message: Message,
    *,
    is_voice: bool,
    edit_caption: bool = False,
    title: bool = False,
    command_message: Message | None = None,
) -> None:
    client = Module.castUser(client)
    media = message.voice if is_voice else message.video_note

    if (not media) or (not message.chat) or (not message.chat.id):
        return

    temp_message: Message | None = None
    wait_message: Message | None = None
    try:
        async with TRANSLATION_LOCK:
            logger.info(
                "Starting %s translation: chat_id=%s message_id=%s",
                "voice" if is_voice else "video note",
                message.chat.id,
                message.id,
            )
            translation_bot = await client.get_users(TRANSLATE_BOT)
            bot_id = translation_bot.id
            logger.debug(
                "Resolved translation bot %s to peer_id=%s",
                TRANSLATE_BOT,
                bot_id,
            )

            if is_voice:
                temp_message = await client.send_voice_wait(
                    bot_id,
                    media.file_id,
                    bot_id,
                    True,
                )
            else:
                temp_message = await client.send_videonote_wait(
                    bot_id,
                    media.file_id,
                    bot_id,
                    True,
                )

            if not temp_message:
                logger.warning(
                    "Translation bot did not respond: chat_id=%s message_id=%s",
                    message.chat.id,
                    message.id,
                )
                return

            if (
                temp_message.text
                and temp_message.text.strip().casefold() == "аудиосообщение принято!"
            ):
                logger.debug(
                    "Translation bot returned a placeholder: chat_id=%s message_id=%s",
                    temp_message.chat.id if temp_message.chat else None,
                    temp_message.id,
                )
                wait_message = await wait_message_edited(
                    temp_message.chat.id if temp_message.chat else bot_id,
                    temp_message,
                    client,
                )
            else:
                logger.debug(
                    "Translation bot returned an immediate result: chat_id=%s message_id=%s",
                    temp_message.chat.id if temp_message.chat else None,
                    temp_message.id,
                )
                wait_message = temp_message

            if not wait_message or not wait_message.text:
                return

            if (
                OVERSIZED_AUDIO_ERROR in wait_message.text
                or "Наблюдаем повышенную активность пользователей." in wait_message.text
            ):
                error = (
                    "Аудио слишком большое. Сейчас поддерживаются файлы до 9 МБ."
                    if OVERSIZED_AUDIO_ERROR in wait_message.text
                    else "Не удалось сделать перевод. Бот загружен."
                )
                if command_message:
                    await command_message.edit(error, parse_mode=ParseMode.MARKDOWN)
                elif edit_caption:
                    await message.edit_caption(error, parse_mode=ParseMode.MARKDOWN)
                else:
                    await message.reply(error, parse_mode=ParseMode.MARKDOWN)
                return

            text = _format_translation(wait_message.text, title=title)
            logger.info(
                "Translation completed: chat_id=%s message_id=%s",
                message.chat.id,
                message.id,
            )
            if command_message:
                await command_message.edit(text, parse_mode=ParseMode.MARKDOWN)
            elif edit_caption:
                await message.edit_caption(text, parse_mode=ParseMode.MARKDOWN)
            else:
                await message.reply(text, parse_mode=ParseMode.MARKDOWN)
    except PeerIdInvalid:
        logger.exception("Translation bot peer is unavailable")
        error = "Не удалось сделать перевод. Отправьте любое сообщение @smartspeech_sber_bot"
        if command_message:
            await command_message.edit(error, parse_mode=ParseMode.MARKDOWN)
        elif edit_caption:
            await message.edit_caption(error, parse_mode=ParseMode.MARKDOWN)
        else:
            await message.reply(error, parse_mode=ParseMode.MARKDOWN)
        return
    except RPCError:
        logger.exception(
            "Telegram API error during translation: chat_id=%s message_id=%s",
            message.chat.id if message.chat else None,
            message.id,
        )
        raise

    finally:
        if temp_message:
            try:
                await temp_message.delete()
            except RPCError:
                logger.exception("Could not delete temporary translation message")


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
    logger.info("Automatic translation enabled=%s", AUTOTRANSLATE)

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

        await _send_translation(
            client,
            reply,
            is_voice=True,
            edit_caption=reply.from_user.id == client.me.id,
            command_message=message,
        )

    elif reply.video_note:
        await _send_translation(
            client,
            reply,
            is_voice=False,
            command_message=message,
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

edit_handler = EditedMessageHandler(_edit_handler)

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
