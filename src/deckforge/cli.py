"""CLI entry — `uv run deckforge` starts the dev server."""

import uvicorn


def main() -> None:
    uvicorn.run(
        "deckforge.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )


if __name__ == "__main__":
    main()
