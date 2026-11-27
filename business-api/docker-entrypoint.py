"""Trusted container bootstrap; never reset existing episode state automatically."""
import os
import sys


def main():
    command = sys.argv[1:] or ["serve"]
    if command == ["serve"]:
        from business_api.database import Database
        # Migrate tables only. User provisioning and episode setup are explicit
        # trusted CLI actions; startup never seeds or changes a user's password.
        Database().migrate()
        command = [
            sys.executable, "-m", "uvicorn", "business_api.app:app",
            "--host", "0.0.0.0", "--port", "8000",
        ]
    os.execvp(command[0], command)


if __name__ == "__main__":
    main()
