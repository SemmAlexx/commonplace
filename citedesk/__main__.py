import argparse
from pathlib import Path
from .config import Settings


def main():
    parser = argparse.ArgumentParser(description="Commonplace local knowledge workspace")
    parser.add_argument("command", choices=["serve", "prepare"], nargs="?", default="serve")
    parser.add_argument("--port", type=int, default=8792)
    parser.add_argument("--data-dir", type=Path, default=Path(".citedesk"))
    parser.add_argument("--model-dir", type=Path, default=Path(".models"))
    parser.add_argument("--with-generator", action="store_true", help="Download the pinned Qwen model with prepare")
    parser.add_argument("--generator", action="store_true", help="Enable MLX local generation (Apple Silicon)")
    args = parser.parse_args()
    if args.command == "prepare":
        from .prepare import prepare
        return prepare(args.model_dir, args.with_generator)
    if not 1024 <= args.port <= 65535:
        parser.error("Port must be between 1024 and 65535.")
    import uvicorn
    from .app import create_app
    settings = Settings(port=args.port, data_dir=args.data_dir.resolve(), model_dir=args.model_dir.resolve(), generator=args.generator)
    uvicorn.run(create_app(settings), host="127.0.0.1", port=args.port, access_log=False)


if __name__ == "__main__":
    main()
