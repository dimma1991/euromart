import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv("/var/www/pyshop/.env")
url = os.environ["DATABASE_URL"]
print("Using:", url)

engine = create_engine(url, future=True)

with engine.connect() as conn:
    result = conn.execute(text('SELECT COUNT(*) FROM "user"'))
    print("Users:", result.scalar())
