from uuid import uuid4

from agentforge.core.schemas import GeneratedFile
from agentforge.tools.workspace import WorkspaceManager


def main():

    workspace = WorkspaceManager(f"workspace/demo-{uuid4().hex[:8]}")

    files = [
        GeneratedFile(
            path="app/main.py",
            content=('def hello():\n    return "Hello AgentForge"\n'),
        ),
        GeneratedFile(
            path="README.md",
            content="# AgentForge Demo\n",
        ),
        GeneratedFile(
            path="requirements.txt",
            content="fastapi\nuvicorn\n",
        ),
    ]

    written = workspace.apply_files(files)

    print(f"\nWorkspace: {workspace.root}")

    print("\n--- CREATED FILES ---")

    for path in written:
        print(path)

    print("\n--- PROJECT CONTEXT ---")

    for path, content in workspace.get_context().items():
        print(f"\nFile: {path}")
        print(content)

    print("\n--- SECURITY TEST ---")

    try:
        workspace.apply_files(
            [
                GeneratedFile(
                    path="../../outside.py",
                    content="Invalid file",
                )
            ]
        )

    except ValueError as exc:
        print(f"Blocked successfully: {exc}")

    else:
        raise AssertionError("Unsafe path was not blocked.")


if __name__ == "__main__":
    main()
