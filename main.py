from fearModule import FearClient, Module

from .handlers import translate


class Translation(Module):
    name: str = "Translation"
    version: str = "1.1.3"
    author: str = "Keva1z"

    def __init__(self, client: FearClient) -> None:
        super().__init__(client)

    def on_load(self) -> None:
        self.add_commands([translate.command, translate.command_at])

    def on_unload(self) -> None:
        pass
