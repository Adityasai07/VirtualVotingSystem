#!/bin/sh
set -eu
python docker/wait_for_db.py
python manage.py check
python manage.py migrate --noinput
python manage.py collectstatic --noinput
exec "$@"
