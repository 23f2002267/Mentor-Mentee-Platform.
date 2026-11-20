"""Run a local PostgreSQL for development from backend/.postgres, with no installer and no Windows service.

Run from the backend folder:

    python -m scripts.local_postgres init     # once: database cluster, app user, databases and .env
    python -m scripts.local_postgres start    # after every restart of the computer
    python -m scripts.local_postgres stop
    python -m scripts.local_postgres status

The PostgreSQL binaries must already be in backend/.postgres/pgsql (see the README).
"""

import argparse
import os
import secrets
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
ROOT = BACKEND / ".postgres"
BIN = ROOT / "pgsql" / "bin"
DATA = ROOT / "data"
LOG = ROOT / "postgres.log"
SUPERUSER_PASSWORD_FILE = ROOT / "superuser-password.txt"
ENV_FILE = BACKEND / ".env"
ENV_EXAMPLE = BACKEND / ".env.example"

PORT = 5432
APP_USER = "mentoring"
APP_DATABASE = "mentoring"
TEST_DATABASE = "mentoring_test"


def run_checked(args: list[str], env: dict[str, str] | None = None) -> None:
    """Run a PostgreSQL tool and stop with its own error message if it fails."""
    result = subprocess.run(args, env=env, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"{Path(args[0]).name} failed:\n{result.stderr or result.stdout}")


def tool(name: str) -> str:
    exe = BIN / (f"{name}.exe" if os.name == "nt" else name)
    if not exe.exists():
        sys.exit(f"{exe} not found. Put the PostgreSQL binaries in {ROOT / 'pgsql'} first (see the README).")
    return str(exe)


def is_running() -> bool:
    if not DATA.exists():
        return False
    result = subprocess.run([tool("pg_ctl"), "-D", str(DATA), "status"], capture_output=True, text=True)
    return result.returncode == 0


def start() -> None:
    if not DATA.exists():
        sys.exit("No database cluster yet. Run: python -m scripts.local_postgres init")
    if is_running():
        print(f"PostgreSQL is already running on localhost:{PORT}.")
        return
    # No output capture: the server process would inherit the pipes and this call would never return.
    result = subprocess.run(
        [tool("pg_ctl"), "-D", str(DATA), "-l", str(LOG), "-o", f"-p {PORT}", "-w", "start"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if result.returncode != 0:
        sys.exit(f"PostgreSQL did not start. See {LOG}")
    print(f"PostgreSQL is running on localhost:{PORT}.")


def stop() -> None:
    if not is_running():
        print("PostgreSQL is not running.")
        return
    run_checked([tool("pg_ctl"), "-D", str(DATA), "-m", "fast", "-w", "stop"])
    print("PostgreSQL stopped.")


def status() -> None:
    print(f"PostgreSQL is running on localhost:{PORT}." if is_running() else "PostgreSQL is not running.")


def _database_url(password: str, database: str) -> str:
    return f"postgresql+psycopg://{APP_USER}:{password}@localhost:{PORT}/{database}"


def _write_env(app_password: str) -> None:
    """Write .env from .env.example, pointing both database URLs at the local server."""
    lines = []
    for line in ENV_EXAMPLE.read_text(encoding="utf-8").splitlines():
        if line.startswith("DATABASE_URL="):
            line = f"DATABASE_URL={_database_url(app_password, APP_DATABASE)}"
        elif line.startswith("TEST_DATABASE_URL="):
            line = f"TEST_DATABASE_URL={_database_url(app_password, TEST_DATABASE)}"
        lines.append(line)
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def init() -> None:
    if DATA.exists():
        sys.exit(f"{DATA} already exists. Delete that folder first to start over (it erases the local databases).")
    if ENV_FILE.exists():
        sys.exit(f"{ENV_FILE} already exists. Move it aside first, so this script can write a fresh one.")

    # URL-safe characters only, so the password works inside DATABASE_URL without escaping.
    superuser_password = secrets.token_urlsafe(24)
    app_password = secrets.token_urlsafe(24)
    SUPERUSER_PASSWORD_FILE.write_text(superuser_password, encoding="utf-8")

    # UTF-8 text with PostgreSQL's built-in locale, so sorting and case rules are the same on every computer.
    # "--locale=C" covers the operating-system settings, because Windows has no "C.UTF-8" locale.
    run_checked([
        tool("initdb"),
        "-D", str(DATA),
        "-U", "postgres",
        "--auth=scram-sha-256",
        f"--pwfile={SUPERUSER_PASSWORD_FILE}",
        "--encoding=UTF8",
        "--locale=C",
        "--locale-provider=builtin",
        "--builtin-locale=C.UTF-8",
    ])
    start()

    psql = [tool("psql"), "-h", "localhost", "-p", str(PORT), "-U", "postgres", "-d", "postgres", "-q", "-v", "ON_ERROR_STOP=1"]
    env = {**os.environ, "PGPASSWORD": superuser_password}
    statements = [
        f"CREATE ROLE {APP_USER} WITH LOGIN PASSWORD '{app_password}'",
        f"CREATE DATABASE {APP_DATABASE} OWNER {APP_USER}",
        f"CREATE DATABASE {TEST_DATABASE} OWNER {APP_USER}",
    ]
    for statement in statements:
        run_checked([*psql, "-c", statement], env=env)

    _write_env(app_password)
    print(f"Created the '{APP_USER}' user and the '{APP_DATABASE}' and '{TEST_DATABASE}' databases.")
    print(f"Wrote {ENV_FILE}. The superuser password is in {SUPERUSER_PASSWORD_FILE}.")


def main() -> None:
    commands = {"init": init, "start": start, "stop": stop, "status": status}
    parser = argparse.ArgumentParser(description="Local PostgreSQL for development.")
    parser.add_argument("command", choices=commands)
    commands[parser.parse_args().command]()


if __name__ == "__main__":
    main()
