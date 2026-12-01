"""Wait for the configured PostgreSQL database without logging credentials."""
import os
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'vvs_project.settings')
import django
django.setup()
from django.db import connections, OperationalError, InterfaceError

deadline = time.monotonic() + int(os.getenv('DB_WAIT_SECONDS', '90'))
while True:
    try:
        with connections['default'].cursor() as cursor:
            cursor.execute('SELECT 1')
        connections.close_all()
        print('PostgreSQL connection ready.', flush=True)
        break
    except (OperationalError, InterfaceError):
        connections.close_all()
        if time.monotonic() >= deadline:
            raise SystemExit('PostgreSQL unavailable. Check DB_HOST, DB_PORT, database, role/password and host access rules.')
        print('Waiting for PostgreSQL...', flush=True)
        time.sleep(2)
