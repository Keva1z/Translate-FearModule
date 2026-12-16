from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_NAME = "fear-module.json"
REQUIRED_FILES = ("fear-module.json", "pyproject.toml", "uv.lock")

MODULE_ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
VERSION_PATTERN = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
ENTRYPOINT_PATTERN = re.compile(r"^[a-zA-Z0-9_./-]+\.py$")

EXCLUDED_DIRS = {
    ".git",
    ".venv",
    ".data",
    ".idea",
    ".vscode",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".hypothesis",
    ".cache",
    ".github",
    "docs",
    ".tox",
    ".nox",
    "__pycache__",
    "__pypackages__",
    "node_modules",
    "venv",
    "env",
    "htmlcov",
    "coverage",
    "build",
    "dist",
    "wheels",
    "scripts",
    "tests",
    "test",
}
EXCLUDED_FILES = {
    ".coverage",
    ".DS_Store",
    "Thumbs.db",
    ".gitignore",
    ".gitattributes",
    ".editorconfig",
    ".pre-commit-config.yaml",
    "AGENTS.md",
    "CONTRIBUTING.md",
    "CODE_OF_CONDUCT.md",
    "SECURITY.md",
    "Makefile",
    "tox.ini",
    "pytest.ini",
    ".coveragerc",
    "README.md",
    ".python-version",
    ".env.example",
    ".env.sample",
    ".env.template",
    "Pipfile",
    "Pipfile.lock",
}
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".log", ".tmp", ".bak", ".orig"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a FUR-compatible ZIP archive and calculate its SHA256.",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output ZIP path (default: dist/<module-id>/<version>.zip).",
    )
    return parser.parse_args()


def load_manifest() -> dict[str, object]:
    manifest_path = ROOT / MANIFEST_NAME
    if not manifest_path.is_file():
        raise ValueError(f"Missing required file: {MANIFEST_NAME}")

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read {MANIFEST_NAME}: {exc}") from exc

    if not isinstance(manifest, dict):
        raise TypeError(f"{MANIFEST_NAME} must contain a JSON object")

    required_fields = (
        "id",
        "name",
        "version",
        "author",
        "description",
        "entrypoint",
        "min_fear_version",
        "license",
    )
    missing = [field for field in required_fields if not manifest.get(field)]
    if missing:
        raise ValueError(f"Missing required manifest fields: {', '.join(missing)}")

    module_id = manifest["id"]
    version = manifest["version"]
    entrypoint = manifest["entrypoint"]

    if not isinstance(module_id, str) or not MODULE_ID_PATTERN.fullmatch(module_id):
        raise ValueError("Manifest field 'id' must be a valid lowercase module ID")

    if not isinstance(version, str) or not VERSION_PATTERN.fullmatch(version):
        raise ValueError("Manifest field 'version' must use MAJOR.MINOR.PATCH")

    if not isinstance(entrypoint, str) or not ENTRYPOINT_PATTERN.fullmatch(entrypoint):
        raise ValueError("Manifest field 'entrypoint' must be a relative Python path")

    entrypoint_path = PurePosixPath(entrypoint)
    if entrypoint_path.is_absolute() or ".." in entrypoint_path.parts:
        raise ValueError("Manifest field 'entrypoint' must be a safe relative path")

    for filename in REQUIRED_FILES:
        if not (ROOT / filename).is_file():
            raise ValueError(f"Missing required file: {filename}")

    entrypoint_file = ROOT.joinpath(*entrypoint_path.parts)
    if entrypoint_file.is_symlink() or not entrypoint_file.is_file():
        raise ValueError(f"Entrypoint does not exist or is a symlink: {entrypoint}")

    return manifest


def validate_dependencies() -> None:
    uv = shutil.which("uv")
    if uv is None:
        raise RuntimeError("uv was not found. Install uv before building the module.")

    print("Checking uv.lock...")
    lock_result = subprocess.run(
        [uv, "lock", "--check", "--quiet", "--project", str(ROOT)],
        cwd=ROOT,
        check=False,
    )
    if lock_result.returncode != 0:
        raise RuntimeError(
            "uv.lock is out of date or invalid. Run 'uv lock' and try again."
        )

    print("Checking dependency installation...")
    with tempfile.TemporaryDirectory(prefix="fear-module-build-") as temp_dir:
        env = os.environ.copy()
        env["UV_PROJECT_ENVIRONMENT"] = str(Path(temp_dir) / ".venv")
        env.pop("VIRTUAL_ENV", None)

        sync_result = subprocess.run(
            [
                uv,
                "sync",
                "--quiet",
                "--locked",
                "--no-dev",
                "--no-install-project",
                "--project",
                str(ROOT),
                "--python",
                sys.executable,
                "--no-progress",
            ],
            cwd=ROOT,
            env=env,
            check=False,
        )

    if sync_result.returncode != 0:
        raise RuntimeError(
            "Dependency installation failed with the same uv sync options "
            "used by FearClient."
        )

    print("Dependency check passed.")


def should_exclude(path: Path, output_path: Path) -> bool:
    if path.is_symlink():
        return True

    relative = path.relative_to(ROOT)
    if path.resolve() == output_path:
        return True

    if any(part in EXCLUDED_DIRS for part in relative.parts):
        return True

    if any(part.endswith(".egg-info") for part in relative.parts):
        return True

    if relative.as_posix() == "scripts/build.py":
        return True

    if path.name in EXCLUDED_FILES:
        return True

    if path.name == ".env" or path.name.startswith(".env."):
        return True

    return path.suffix.lower() in EXCLUDED_SUFFIXES


def collect_files(output_path: Path) -> list[Path]:
    files = [
        path
        for path in ROOT.rglob("*")
        if path.is_file() and not should_exclude(path, output_path)
    ]
    return sorted(files, key=lambda path: path.relative_to(ROOT).as_posix())


def calculate_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_archive(output_path: Path, files: list[Path]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = output_path.with_suffix(output_path.suffix + ".tmp")

    try:
        with zipfile.ZipFile(
            temporary_path,
            mode="w",
            compression=zipfile.ZIP_DEFLATED,
            compresslevel=9,
        ) as archive:
            for path in files:
                archive.write(
                    path,
                    arcname=path.relative_to(ROOT).as_posix(),
                )

        temporary_path.replace(output_path)
    finally:
        temporary_path.unlink(missing_ok=True)


def main() -> int:
    args = parse_args()

    try:
        manifest = load_manifest()
        validate_dependencies()

        module_id = str(manifest["id"])
        version = str(manifest["version"])

        output_path = (
            args.output
            if args.output is not None
            else Path("dist") / module_id / f"{version}.zip"
        )
        if not output_path.is_absolute():
            output_path = ROOT / output_path
        output_path = output_path.resolve()

        files = collect_files(output_path)
        if not files:
            raise ValueError("No files found to include in the archive")

        build_archive(output_path, files)
        checksum = calculate_sha256(output_path)

    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as exc:
        print(f"Build failed: {exc}", file=sys.stderr)
        return 1

    archive_display = (
        output_path.relative_to(ROOT)
        if output_path.is_relative_to(ROOT)
        else output_path
    )
    print(f"Module:  {module_id}@{version}")
    print(f"Archive: {archive_display}")
    print(f"Files:   {len(files)}")
    print(f"Size:    {output_path.stat().st_size:,} bytes")
    print(f"SHA256:  {checksum}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
