"""Copies the SQLite database out and back; server.sh runs this in a container beside the data. Standard library only.

    python backup.py save /data/app.db > copy.db      also while the app runs
    python backup.py restore /data/app.db < copy.db   only while the app is stopped
    python backup.py schema /data/app.db              prints a mark of the tables

Exit code 3: there is no database.
"""

import hashlib
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

NO_DATABASE = 3
REPLACED = "before-restore.db"
# A journal belongs to its database and must never meet another one.
COMPANIONS = ("", "-journal", "-wal", "-shm")


def main() -> None:
    action, name = sys.argv[1:]
    path = Path(name).resolve()
    if action == "restore":
        restore(path, sys.stdin.buffer.read())
        return
    if not path.exists():
        print(f"there is no file {path}", file=sys.stderr)
        sys.exit(NO_DATABASE)
    if action == "save":
        sys.stdout.buffer.write(save(path))
    elif action == "schema":
        with closing(sqlite3.connect(path)) as db:
            tables = db.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL ORDER BY name").fetchall()
            print(db.execute("PRAGMA user_version").fetchone()[0], hashlib.sha256(repr(tables).encode()).hexdigest()[:16])
    else:
        sys.exit(f"Unknown action: {action}")


def save(path: Path) -> bytes:
    """A whole copy of the database at one moment. Raises sqlite3.Error when it is damaged."""
    with closing(sqlite3.connect(path)) as db, closing(sqlite3.connect(":memory:")) as copy:
        db.backup(copy)
        check(copy)
        return copy.serialize()


def restore(path: Path, content: bytes) -> None:
    """Put a copy in place of the database, which stays beside it as before-restore.db."""
    draft = path.with_name("restore.tmp")
    with open(draft, "wb") as file:
        file.write(content)
        file.flush()
        os.fsync(file.fileno())
    try:
        with closing(sqlite3.connect(draft)) as db:
            check(db)
    except sqlite3.Error:
        draft.unlink()
        raise
    for ending in COMPANIONS:
        path.with_name(REPLACED + ending).unlink(missing_ok=True)
    for ending in COMPANIONS:
        old = path.with_name(path.name + ending)
        if old.exists():
            old.replace(path.with_name(REPLACED + ending))
    draft.replace(path)


def check(db: sqlite3.Connection) -> None:
    if (result := db.execute("PRAGMA quick_check").fetchone()[0]) != "ok":
        raise sqlite3.DatabaseError(f"the database is damaged: {result}")


if __name__ == "__main__":
    main()
