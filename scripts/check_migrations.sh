#!/usr/bin/env bash
set -euo pipefail
cd /var/www/pyshop
source venv/bin/activate
export PYTHONPATH=/var/www/pyshop
set -a; [ -f .env ] && . ./.env; set +a
HEAD=$(alembic heads | awk '{print $1}')
CUR=$(alembic current | awk '{print $1}')
if [[ -z "$HEAD" ]]; then echo "No HEAD"; exit 1; fi
if [[ "$HEAD" != "$CUR" ]]; then echo "Mismatch CUR=$CUR HEAD=$HEAD"; exit 2; fi
if [[ $(alembic branches | wc -l) -ne 0 ]]; then echo "Branches exist"; exit 3; fi
alembic revision --autogenerate -m ci-smoke >/dev/null 2>&1 || true
LAST=$(ls -t migrations/versions/*.py 2>/dev/null | head -n1 || true)
if [[ -n "$LAST" ]] && grep -Eq "op\.(create_|drop_|add_|alter_)" "$LAST"; then
  echo "Autogenerate produced ops: $LAST"; exit 4
fi
rm -f "$LAST" 2>/dev/null || true
echo "OK"
