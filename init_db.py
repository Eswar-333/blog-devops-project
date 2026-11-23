"""Create database tables. Retries until MySQL is ready (used at container start)."""
import sys
import time

from sqlalchemy.exc import OperationalError

from app import create_app, db

app = create_app()

with app.app_context():
    for attempt in range(1, 31):
        try:
            db.create_all()
            print("Database tables are ready.")
            sys.exit(0)
        except OperationalError as exc:
            print(f"[{attempt}/30] Database not ready yet: {exc.__class__.__name__}. Retrying in 2s...")
            time.sleep(2)
    print("Could not connect to the database.")
    sys.exit(1)
