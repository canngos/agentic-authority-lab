"""Smoke-launcher process wrapper: stdin shutdown lets uvicorn and exporters drain."""
import argparse
import sys
import threading
import uvicorn
from .telemetry import shutdown


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("app")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--factory", action="store_true")
    args = parser.parse_args()
    server = uvicorn.Server(uvicorn.Config(args.app, host="127.0.0.1", port=args.port,
                                           factory=args.factory, log_level="critical"))
    def wait_for_launcher():
        sys.stdin.readline()
        server.should_exit = True
    threading.Thread(target=wait_for_launcher, daemon=True).start()
    try:
        server.run()
    finally:
        shutdown()


if __name__ == "__main__":
    main()
