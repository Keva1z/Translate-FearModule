from typing import TYPE_CHECKING

from fearModule import FearClient, Module

if TYPE_CHECKING:
    from handlers import translate

from .handlers import translate  # ty: ignore[import-not-found]


class Translation(Module):
    name: str = "Translation"
    version: str = "1.1.4"
    author: str = "Keva1z"

    def __init__(self, client: FearClient) -> None:
        super().__init__(client)

    def on_load(self) -> None:
        self.add_commands([translate.command, translate.command_at])

    def on_unload(self) -> None:
        pass
