from fearModule import ClientType, Command, Module
from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.handlers import MessageHandler
from pyrogram.types import Message


async def example_handler(client: Client, message: Message) -> None:
    client = Module.castUser(client)

    if message.chat:
        await message.edit(
            "**Example module message edit**", parse_mode=ParseMode.MARKDOWN
        )


command = Command("example", ".", "Example command", ClientType.USER)

handler = MessageHandler(
    example_handler,
    command.filter & filters.me,
)

command.add_handler(handler)
