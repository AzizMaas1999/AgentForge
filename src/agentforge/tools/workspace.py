import re
import stat
from pathlib import Path

from agentforge.core.schemas import GeneratedFile

ALLOWED_EXTENSIONS = {
    ".py",
    ".txt",
    ".md",
    ".json",
    ".toml",
    ".yaml",
    ".yml",
    ".ini",
    ".cfg",
    ".sql",
}

RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(10)),
    *(f"LPT{i}" for i in range(10)),
}

MAX_CONTEXT_BYTES = 60000


class WorkspaceManager:
    def __init__(self, root: str | Path):
        self.root = Path(root).absolute()

        self._inspect(self.root, directory=True)

        self.root.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._inspect(self.root, directory=True)

    @staticmethod
    def _inspect(
        path: Path,
        directory: bool,
    ) -> None:

        try:
            info = path.lstat()

        except FileNotFoundError:
            return

        attributes = getattr(
            info,
            "st_file_attributes",
            0,
        )

        reparse_flag = getattr(
            stat,
            "FILE_ATTRIBUTE_REPARSE_POINT",
            0x400,
        )

        if stat.S_ISLNK(info.st_mode) or attributes & reparse_flag:
            raise ValueError(f"Links are not allowed: {path}")

        if directory:
            if not stat.S_ISDIR(info.st_mode):
                raise ValueError(f"Expected a directory: {path}")

        else:
            if not stat.S_ISREG(info.st_mode):
                raise ValueError(f"Expected a regular file: {path}")

            if info.st_nlink > 1:
                raise ValueError(f"Hard links are not allowed: {path}")

    @staticmethod
    def _validate_path(path: str) -> list[str]:

        parts = path.split("/")

        for part in parts:
            if not re.fullmatch(
                r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,79}",
                part,
            ):
                raise ValueError(f"Invalid file path: {path}")

            if part.endswith("."):
                raise ValueError(f"Invalid file path: {path}")

            base_name = part.split(".")[0].upper()

            if base_name in RESERVED_NAMES:
                raise ValueError(f"Reserved filename: {part}")

        extension = Path(parts[-1]).suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:
            raise ValueError(f"Unsupported file extension: {path}")

        return parts

    def _safe_target(self, path: str) -> Path:

        parts = self._validate_path(path)

        self._inspect(self.root, directory=True)

        current = self.root

        for index, part in enumerate(parts):
            if current.is_dir():
                for entry in current.iterdir():
                    if entry.name.casefold() == part.casefold() and entry.name != part:
                        raise ValueError(f"Filename case conflict: {path}")

            current = current / part

            self._inspect(
                current,
                directory=index < len(parts) - 1,
            )

        return current

    def apply_files(
        self,
        files: list[GeneratedFile],
    ) -> list[str]:

        targets = []
        seen_files = set()
        seen_paths = {}

        # Validate the entire batch before writing.
        for file in files:
            parts = self._validate_path(file.path)

            for index in range(1, len(parts) + 1):
                prefix = "/".join(parts[:index])
                key = prefix.casefold()

                previous = seen_paths.get(key)

                if previous is not None and previous != prefix:
                    raise ValueError(f"Filename case conflict: {file.path}")

                seen_paths[key] = prefix

            key = file.path.casefold()

            if key in seen_files:
                raise ValueError(f"Duplicate file path: {file.path}")

            seen_files.add(key)

            target = self._safe_target(file.path)

            targets.append((file, target))

        # Reject file/directory conflicts.
        for key in seen_files:
            if any(other.startswith(key + "/") for other in seen_files):
                raise ValueError(f"File/directory conflict: {key}")

        written_files = []

        for file, target in targets:
            target.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            target = self._safe_target(file.path)

            target.write_text(
                file.content,
                encoding="utf-8",
                newline="\n",
            )

            written_files.append(file.path)

        return written_files

    def read_file(self, path: str) -> str:

        target = self._safe_target(path)

        with target.open("rb") as source:
            data = source.read(MAX_CONTEXT_BYTES + 1)

        if len(data) > MAX_CONTEXT_BYTES:
            raise ValueError(f"File exceeds context limit: {path}")

        return data.decode("utf-8")

    def list_files(self) -> list[str]:

        files = []

        def visit(directory: Path) -> None:

            self._inspect(directory, directory=True)

            for entry in sorted(directory.iterdir()):
                if entry.name.startswith("."):
                    continue

                if entry.name == "__pycache__":
                    continue

                if entry.is_dir():
                    self._inspect(
                        entry,
                        directory=True,
                    )

                    visit(entry)

                else:
                    relative = entry.relative_to(self.root).as_posix()

                    try:
                        self._validate_path(relative)

                    except ValueError:
                        continue

                    self._safe_target(relative)

                    files.append(relative)

        visit(self.root)

        return sorted(files)

    def get_context(self) -> dict[str, str]:

        context = {}
        total_bytes = 0

        for path in self.list_files():
            content = self.read_file(path)

            total_bytes += len(content.encode("utf-8")) + len(path.encode("utf-8"))

            if total_bytes > MAX_CONTEXT_BYTES:
                raise ValueError("Workspace exceeds context limit.")

            context[path] = content

        return context
