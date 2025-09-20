ZIP contents:
- app/models/generated_models.py  (SQLAlchemy models from your SQL schema)
- app/models/__init__.py          (exports Base)
- migrations/env.py               (safe autogenerate config)

Install:
1) Upload to /var/www/pyshop/
2) Backup: cp migrations/env.py migrations/env.py.bak
3) Copy files from zip (merge app/models, replace migrations/env.py)
4) venv: pip install sqlalchemy alembic psycopg2-binary (or psycopg[binary])
5) export PYTHONPATH=/var/www/pyshop
6) alembic revision --autogenerate -m "sync models" && alembic upgrade head
