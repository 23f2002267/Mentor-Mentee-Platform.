"""Create another admin account. The first one is made on startup (ADMIN_EMAIL and ADMIN_PASSWORD in .env).

    python -m scripts.create_admin admin@study.iitm.ac.in "Full Name"

It asks for the password twice (at least 8 characters).
"""

import sys
from getpass import getpass

from app.db.session import SessionLocal
from app.services.users import create_admin


def main(args: list[str]) -> None:
    if len(args) != 2:
        sys.exit(__doc__)
    password = getpass("Password: ")
    if password != getpass("Password again: "):
        sys.exit("The passwords don't match.")
    with SessionLocal() as session:
        try:
            user = create_admin(session, args[0], args[1], password)
        except ValueError as exc:
            sys.exit(str(exc))
        print(f"Created admin {user.email}. Log in with POST /api/auth/login.")


if __name__ == "__main__":
    main(sys.argv[1:])
