"""Command-line entry point."""
import argparse
import json
from .config import load_config
from .pipeline import run_pipeline


def main():
    parser = argparse.ArgumentParser(prog="wonderverse")
    parser.add_argument("command", choices=["check", "produce"])
    parser.add_argument("--format", choices=["shorts", "long"], default="shorts")
    parser.add_argument("--upload", action="store_true", help="Upload privately using configured OAuth credentials.")
    parser.add_argument("--publish", action="store_true", help="Publish publicly after the media quality gate.")
    args = parser.parse_args()
    cfg = load_config()
    if args.command == "check":
        print("Configuration OK. Zero-cost policy validated.")
        print(f"Repository: {cfg.project_root}")
        return
    print(json.dumps(run_pipeline(cfg.project_root, args.format, args.upload, args.publish), indent=2))


if __name__ == "__main__":
    main()
