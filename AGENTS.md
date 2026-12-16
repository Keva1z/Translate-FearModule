# AGENTS.md

Instructions for AI coding agents working in this repository.

Follow these rules when modifying the project. Prioritize existing conventions, verified behavior, and minimal changes.

## Project

Fear Module Template is a starter template for [FearClient](https://github.com/Fear-Selfbot).

**Stack:** Python, Kurigram, FearModule SDK, uv, Ruff.

- Kurigram is installed as `kurigram` but uses the `pyrogram` import namespace.
- FearModule SDK components are imported through `fearModule`.
- Use `uv` for dependency management and Ruff for linting and formatting.

## Repository Context

Before making changes, inspect the relevant files:

- `README.md`, `pyproject.toml`, `uv.lock`
- `main.py`, `fear-module.json`
- `handlers/`, `scripts/`, `docs/`

### FearModule SDK

When working with SDK functionality, consult the [FearModule repository](https://github.com/Fear-Selfbot/FearModule), including its documentation, references, and source code.

Verify API signatures, lifecycle behavior, and compatibility with the SDK revision used by this project. Never assume that APIs from newer versions or generic Pyrogram examples are supported.

### Documentation

`docs/` contains project-specific documentation and references.

Read relevant documents before implementing related functionality. Preserve existing structure and keep documentation consistent with the code. Do not reorganize or introduce documentation frameworks without a clear reason.

## Development Guidelines

- Understand existing code before modifying it.
- Follow the current architecture and naming conventions.
- Keep changes focused; avoid unrelated refactoring.
- Prefer SDK functionality over custom implementations.
- Maintain type annotations and proper async behavior.
- Handle resources and cleanup according to the module lifecycle.
- Avoid unnecessary dependencies, abstractions, and configuration.
- Never overwrite or revert unrelated user changes.
- Never invent API behavior, test results, or implementation details.

### Architecture

- `main.py` is the module entrypoint.
- The module class must implement the FearModule SDK interface.
- Keep handlers in `handlers/`.
- Follow existing registration, import, and lifecycle patterns.
- Verify compatibility before adapting external examples.

## Versioning

Every successfully completed code fix, feature, or improvement must include a SemVer version bump.

Keep these three versions identical:

1. `fear-module.json` → `version`
2. `main.py` → module class `version`
3. `pyproject.toml` → `[project].version`

Use the following rules:

- **PATCH:** bug fixes and minor corrections.
- **MINOR:** backward-compatible functionality.
- **MAJOR:** breaking changes.

Use one increment per completed task. Do not bump versions for investigations or changes that do not modify project code.

Update `uv.lock` whenever the project version or dependency metadata changes.

## Dependencies

Use `uv` exclusively for dependency and environment management.

```bash
uv sync
uv add <package>
uv remove <package>
uv lock
uv lock --check
uv run <command>
```

Keep `uv.lock` synchronized with `pyproject.toml`.

If `uv` is unavailable, update the lockfile manually when possible. Preserve its format and never fabricate hashes, package versions, or source revisions. If a valid update cannot be produced, report the limitation explicitly.

## Code Quality

Use the existing Ruff configuration.

Run applicable checks:

```bash
uv run ruff check .
uv run ruff format --check .
```

Apply fixes when needed:

```bash
uv run ruff check . --fix
uv run ruff format .
```

Review automatic changes. Do not disable lint rules merely to pass checks.

## Testing and Build

Run relevant tests and checks based on the scope of the change:

- Ruff linting and formatting.
- Syntax and import checks.
- Dependency and lockfile validation.
- Project build when packaging or metadata is affected.

Inspect `README.md` and `scripts/` for the actual build command. Do not assume commands exist.

Never claim a check passed unless it was actually executed.

## Metadata and Security

Keep `fear-module.json` valid:

- The entrypoint must exist.
- The module ID must follow the established naming convention.
- Version declarations must match.
- Runtime compatibility metadata must reflect actual requirements.

Never hardcode credentials or commit secrets, local environment files, or sensitive runtime data.

## Workflow

For each task:

1. Inspect relevant code, documentation, and SDK references.
2. Identify the required changes and compatibility concerns.
3. Implement the smallest appropriate solution.
4. Update documentation when behavior or usage changes.
5. Synchronize version declarations and `uv.lock` as required.
6. Run relevant checks and inspect the final diff.

## Completion Report

Briefly report:

- Changes made.
- Files affected.
- New version.
- Checks executed and their results.
- Any unresolved issues or verification limitations.

A task is complete only when the implementation and required project metadata are consistent.
