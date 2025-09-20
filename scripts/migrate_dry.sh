#!/usr/bin/env bash
set -euo pipefail
cd /var/www/pyshop
source venv/bin/activate
export PYTHONPATH=/var/www/pyshop
set -a; [ -f .env ] && . ./.env; set +a
alembic upgrade head --sql | sed -n '1,160p'
