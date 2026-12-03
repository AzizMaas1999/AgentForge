import pytest

from agentforge.core.schemas import GeneratedFile
from agentforge.tools.workspace import WorkspaceManager


@pytest.fixture
def workspace(tmp_path):

    return WorkspaceManager(tmp_path / "project")


def test_create_file(workspace):

    files = [
        GeneratedFile(
            path="app/main.py",
            content="print('Hello')",
        )
    ]

    written = workspace.apply_files(files)

    assert written == ["app/main.py"]

    assert workspace.read_file("app/main.py") == "print('Hello')"


def test_update_existing_file(workspace):

    workspace.apply_files(
        [
            GeneratedFile(
                path="main.py",
                content="version = 1",
            )
        ]
    )

    workspace.apply_files(
        [
            GeneratedFile(
                path="main.py",
                content="version = 2",
            )
        ]
    )

    assert workspace.read_file("main.py") == "version = 2"

    assert workspace.get_context() == {"main.py": "version = 2"}


@pytest.mark.parametrize(
    "path",
    [
        "../outside.py",
        "/outside.py",
        "C:/outside.py",
        r"app\main.py",
        "app/main.py:stream",
        "app/NUL.py",
        ".env",
        "run.exe",
    ],
)
def test_reject_unsafe_paths(workspace, path):

    with pytest.raises(ValueError):
        workspace.apply_files(
            [
                GeneratedFile(
                    path=path,
                    content="Invalid",
                )
            ]
        )

    assert workspace.list_files() == []


def test_validate_before_writing(workspace):

    files = [
        GeneratedFile(
            path="valid.py",
            content="x = 1",
        ),
        GeneratedFile(
            path="../outside.py",
            content="Invalid",
        ),
    ]

    with pytest.raises(ValueError):
        workspace.apply_files(files)

    assert workspace.list_files() == []


def test_duplicate_paths(workspace):

    files = [
        GeneratedFile(
            path="main.py",
            content="x = 1",
        ),
        GeneratedFile(
            path="MAIN.py",
            content="x = 2",
        ),
    ]

    with pytest.raises(ValueError):
        workspace.apply_files(files)

    assert workspace.list_files() == []


def test_file_directory_conflict(workspace):

    files = [
        GeneratedFile(
            path="app.py",
            content="x = 1",
        ),
        GeneratedFile(
            path="app.py/main.py",
            content="x = 2",
        ),
    ]

    with pytest.raises(ValueError):
        workspace.apply_files(files)

    assert workspace.list_files() == []


def test_symlink_rejected(workspace, tmp_path):

    outside = tmp_path / "outside.py"

    outside.write_text(
        "original content",
        encoding="utf-8",
    )

    link = workspace.root / "link.py"

    try:
        link.symlink_to(outside)

    except OSError:
        pytest.skip("Symbolic links unavailable.")

    with pytest.raises(ValueError):
        workspace.apply_files(
            [
                GeneratedFile(
                    path="link.py",
                    content="modified content",
                )
            ]
        )

    assert outside.read_text(encoding="utf-8") == "original content"


def test_context_limit(workspace):

    workspace.apply_files(
        [
            GeneratedFile(
                path="first.txt",
                content="a" * 31000,
            ),
            GeneratedFile(
                path="second.txt",
                content="b" * 31000,
            ),
        ]
    )

    with pytest.raises(
        ValueError,
        match="context limit",
    ):
        workspace.get_context()
