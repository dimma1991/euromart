# PyShop — მინიმალური ონლაინ მაღაზია Flask-ზე

ფუნქციონალი
- კატალოგი + ძებნა კატეგორიით
- პროდუქტის დეტალი
- კალათა (session cookie-ზე)
- შეკვეთის გაფორმება (SQLite)
- REST-სიმპათიური JSON `/api/products`

## როგორ გავუშვათ ლოკალურად (ან სერვერზე venv-ში)
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
python seed.py           # შექმნის shop.db-ს და ჩატვირთავს ნიმუშებს
flask --app app run --debug
# გახსენით http://127.0.0.1:5000
```

## Gunicorn-ით გაშვება
```bash
gunicorn -w 2 -b 127.0.0.1:8000 app:app
```
