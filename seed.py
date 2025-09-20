from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from models import Base, Product, Category

engine = create_engine("sqlite:///shop.db", future=True)
Base.metadata.create_all(engine)

with Session(engine) as db:
    cats = {
        "წიგნები": "books",
        "ელექტრონიკა": "electronics",
        "აქსესუარები": "accessories"
    }
    cat_objs = {}
    for name, slug in cats.items():
        c = db.query(Category).filter_by(slug=slug).first()
        if not c:
            c = Category(name=name, slug=slug)
            db.add(c)
            db.flush()
        cat_objs[slug] = c

    sample = [
        ("Flask ვებ-დეველოპმენტი", "სასწავლო ელექტრონული წიგნი Flask-ზე.", 19.99, "https://placehold.co/600x400", "books"),
        ("უკაბელო ყურსასმენები", "Bluetooth 5.3, ANC.", 59.90, "https://placehold.co/600x400", "electronics"),
        ("USB-C კაბელი 1მ", "სწრაფი დატენვა, ძლიერი ბრედი.", 7.50, "https://placehold.co/600x400", "accessories"),
        ("Python საწყისი კურსი", "PDF/ebook — 120 გვერდი.", 12.00, "https://placehold.co/600x400", "books"),
    ]

    for name, desc, price, img, slug in sample:
        p = Product(name=name, description=desc, price=price, image_url=img, category=cat_objs[slug])
        db.add(p)

    db.commit()
print("Seed OK")
