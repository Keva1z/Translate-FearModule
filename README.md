# Fear Module Template

**The official starter template for FearClient modules.**

This repository provides a ready-to-use project structure for developing modules for [FearClient](https://github.com/Fear-Selfbot).

Use this template to create your own module without manually configuring the project.

## Getting Started

### 1. Create your repository

Click **Use this template** on GitHub and create a new repository for your module.

### 2. Clone your repository

```bash
git clone https://github.com/USERNAME/MODULE-NAME.git
cd MODULE-NAME
```

### 3. Install dependencies

This template uses [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

### 4. Start developing

Modify `main.py` and add your handlers inside `handlers/`. Use package-relative imports inside your module, for example `from .handlers import example`.

## Project Structure

```text
module/
├── handlers/
│   ├── __init__.py
│   └── example.py
├── scripts/
│   └── build.py
├── fear-module.json
├── pyproject.toml
├── uv.lock
├── main.py
└── README.md
```

| File | Description |
|---|---|
| `main.py` | Module entrypoint and module class |
| `fear-module.json` | Module metadata and compatibility information |
| `pyproject.toml` | Project configuration and dependencies |
| `uv.lock` | Locked dependency versions |
| `handlers/` | Command handlers and related logic |
| `scripts/build.py` | Builds a FUR-compatible ZIP archive and calculates its SHA256 |

## Module Structure

Every module must define a class inheriting from `Module`.

```python
from fearModule import FearClient, Module

class MyModule(Module):
    name = "My Module"
    version = "1.0.0"
    author = "Your Name"

    def __init__(self, client: FearClient) -> None:
        super().__init__(client)

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass
```

Register commands in `on_load()`:

```python
def on_load(self) -> None:
    self.add_commands([my_command])
```

## Dependencies

Add dependencies using uv:

```bash
uv add package-name
```

After changing dependencies, commit the updated `uv.lock`.

## Module Metadata

Edit `fear-module.json` before publishing.

Make sure the following fields are correct:

- `id`
- `name`
- `version`
- `author`
- `description`
- `entrypoint`
- `min_fear_version`
- `license`

The module ID must be unique and use lowercase letters, numbers, and hyphens.

## Publishing

Modules can be submitted to the [Fear User Repository](https://github.com/Fear-Selfbot/Fear-User-Repository).

Before submitting:

1. Verify the module works correctly.
2. Update its version in `fear-module.json`.
3. Ensure dependencies are locked.
4. Build the archive:

   ```bash
   uv run scripts/build.py
   ```

   The script checks that `uv.lock` matches `pyproject.toml`, then runs the same locked production dependency installation used by FearClient (`uv sync --locked --no-dev --no-install-project`) in a temporary environment. It creates `dist/<module-id>/<version>.zip` and prints its SHA256 checksum only if these checks pass. The temporary environment is removed afterward. The script also validates the manifest and required files, and excludes Git metadata, virtual environments, caches, local environment files, and the build script itself.

   You can choose another output path with `--output`:

   ```bash
   uv run scripts/build.py --output ../my-module.zip
   ```

5. Copy the generated ZIP to `modules/<module-id>/<version>.zip` in your FUR fork and use the printed SHA256 in `registry.json`.
6. Submit a Pull Request.

See the [FUR contribution guidelines](https://github.com/Fear-Selfbot/Fear-User-Repository/blob/main/CONTRIBUTING.md) for details.

## Resources

- [FearClient](https://github.com/Fear-Selfbot)
- [Fear Module SDK](https://github.com/Fear-Selfbot/fearModule)
- [Fear User Repository](https://github.com/Fear-Selfbot/Fear-User-Repository)
- [uv Documentation](https://docs.astral.sh/uv/)

## License

This template is distributed under the MIT License.
