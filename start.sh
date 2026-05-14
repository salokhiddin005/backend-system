#!/bin/bash
set -e
echo "Collecting static files..."
python manage.py collectstatic --noinput
echo "Running migrations..."
python manage.py migrate
echo "Seeding data..."
python manage.py seed_data
echo "Starting server..."
gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2
