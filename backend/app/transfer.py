"""Copy existing app data to an empty, migrated PostgreSQL database.

Credentials are read only from SOURCE_DATABASE_URL and TARGET_DATABASE_URL.
Stop the old app during cutover. No credentials or record contents are printed.
"""

import os

from sqlalchemy import create_engine, select, text

from .db import Base


def normalize(url):
    if url.startswith(("postgres://", "postgresql://")):
        return "postgresql+psycopg://" + url.split("://", 1)[1]
    return url


def transfer(source, target):
    if source.url == target.url:
        raise ValueError("Source and target must be different databases.")
    if source.dialect.name != "postgresql" or target.dialect.name != "postgresql":
        raise ValueError("This transfer requires PostgreSQL on both sides.")
    tables = list(Base.metadata.sorted_tables)
    names = ", ".join('"' + table.name + '"' for table in tables)
    with source.connect().execution_options(isolation_level="REPEATABLE READ") as read:
        with read.begin():
            # Prevent the source snapshot changing while records are copied.
            read.execute(text("LOCK TABLE " + names + " IN SHARE MODE"))
            with target.begin() as write:
                write.execute(text("LOCK TABLE " + names + " IN EXCLUSIVE MODE"))
                source_version = read.scalar(text("SELECT version_num FROM alembic_version"))
                target_version = write.scalar(text("SELECT version_num FROM alembic_version"))
                if not source_version or source_version != target_version:
                    raise ValueError("Run the same Alembic migrations on both databases first.")
                for table in tables:
                    if write.execute(select(table).limit(1)).first() is not None:
                        raise ValueError(
                            "Target contains application data; nothing was overwritten."
                        )
                counts = {}
                for table in tables:
                    rows = [dict(row) for row in read.execute(select(table)).mappings()]
                    if rows:
                        write.execute(table.insert(), rows)
                    counts[table.name] = len(rows)
                # Explicitly copied IDs must not collide with future inserts.
                for table in tables:
                    if "id" in table.c:
                        write.execute(
                            text(
                                "SELECT setval(pg_get_serial_sequence(:table, 'id'), COALESCE(MAX(id), 1), MAX(id) IS NOT NULL) FROM \""
                                + table.name
                                + '"'
                            ),
                            {"table": table.name},
                        )
                return counts


def main():
    source_url = os.environ.get("SOURCE_DATABASE_URL")
    target_url = os.environ.get("TARGET_DATABASE_URL")
    if not source_url or not target_url:
        raise SystemExit(
            "Set SOURCE_DATABASE_URL and TARGET_DATABASE_URL securely in your environment."
        )
    source = create_engine(normalize(source_url), pool_pre_ping=True)
    target = create_engine(normalize(target_url), pool_pre_ping=True)
    try:
        counts = transfer(source, target)
        print("Data copied successfully. Row counts:", counts)
    except ValueError as error:
        raise SystemExit(str(error))
    except Exception:
        raise SystemExit(
            "Transfer failed; application rows were not committed. Check database access and migrations."
        )
    finally:
        source.dispose()
        target.dispose()


if __name__ == "__main__":
    main()
