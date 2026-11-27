import argparse
import json
from .artifacts import inspect_run


def main():
    parser = argparse.ArgumentParser(description="Record or inspect a local scripted experiment; no scoring or LLM execution.")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("smoke")
    run.add_argument("--output", required=True)
    run.add_argument("--condition", choices=("C1", "C2", "C3"), default="C3")
    inspect = commands.add_parser("inspect")
    inspect.add_argument("directory")
    args = parser.parse_args()
    if args.command == "smoke":
        from .smoke import smoke
        try:
            result = smoke(args.output, args.condition)
        except Exception as exc:
            parser.exit(1, f"Recording interrupted ({type(exc).__name__}); inspect the local run status.\n")
    else:
        result = inspect_run(args.directory)
    print(json.dumps(result, indent=2))
    if result["status"] != "complete" or not result["integrity_ok"] or not result["coverage_ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
