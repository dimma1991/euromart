import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from models import Base, Category, Order, OrderItem, Product, User

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

SQLITE_URL = "sqlite:////var/www/pyshop/shop.db"
PG_URL = os.environ["DATABASE_URL"]

src = create_engine(SQLITE_URL, future=True)
dst = create_engine(PG_URL, future=True)


def copy_table(model):
    with Session(src) as ssrc, Session(dst) as sdst:
        rows = ssrc.query(model).all()
        for r in rows:
            sdst.merge(r)  # merge = update or insert
        sdst.commit()
        print(f"Copied {model.__tablename__}: {len(rows)} rows")


if __name__ == "__main__":
    Base.metadata.create_all(dst)
    copy_table(Category)
    copy_table(Product)
    copy_table(User)
    copy_table(Order)
    copy_table(OrderItem)
