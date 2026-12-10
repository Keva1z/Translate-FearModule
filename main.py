from fearModule import FearClient, Module

from handlers import example


class Example(Module):
    name: str = "Example"
    version: str = "1.0.0"
    author: str = "Author"

    def __init__(self, client: FearClient) -> None:
        super().__init__(client)

    def on_load(self) -> None:
        self.add_commands([example.command])

    def on_unload(self) -> None:
        pass
