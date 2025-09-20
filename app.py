import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash, abort
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.middleware.proxy_fix import ProxyFix
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import Session as OrmSession

from models import Base, User, Customer, Category, Product, ProductImage, Order, OrderItem

def create_app():
    app = Flask(__name__)
    app.config.update(
        SESSION_COOKIE_SECURE=False,
        REMEMBER_COOKIE_SECURE=False,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1)

    # ENV
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_path):
        from dotenv import load_dotenv
        load_dotenv(dotenv_path=env_path, override=True)
        app.logger.warning("Loaded .env from: %s", env_path)
    app.secret_key = os.environ.get("SECRET_KEY", "fallback-secret")

    DB_URL = os.environ.get("DATABASE_URL")
    if not DB_URL:
        raise RuntimeError("DATABASE_URL is not set")
    engine = create_engine(DB_URL, echo=False, future=True)

    # ======= Auth =======
    login_manager = LoginManager()
    login_manager.login_view = "login"
    login_manager.init_app(app)

    class UserObj(UserMixin):
        def __init__(self, row: User):
            self.id = row.id
            self.email = row.email
            self.is_admin = row.is_admin

    @login_manager.user_loader
    def load_user(user_id: str):
        with OrmSession(engine) as db:
            u = db.get(User, int(user_id))
            return UserObj(u) if u else None

    # ======= Helpers =======
    def current_customer_id(db: OrmSession):
        if not current_user.is_authenticated:
            return None
        cust = db.execute(select(Customer).where(Customer.user_id == int(current_user.id))).scalar_one_or_none()
        return cust.id if cust else None

    # ======= Routes =======
    @app.route("/")
    def home():
        q = request.args.get("q", "").strip()
        with OrmSession(engine) as db:
            categories = db.execute(select(Category).order_by(Category.name)).scalars().all()
            query = select(Product).where(Product.is_active.is_(True)).order_by(Product.id.desc()).limit(12)
            if q:
                like = f"%{q}%"
                query = select(Product).where(Product.title.ilike(like))
            featured = db.execute(query).scalars().all()
        return render_template("home.html", categories=categories, featured=featured)

    @app.route("/catalog")
    def catalog():
        q = request.args.get("q", "").strip()
        cat = request.args.get("cat", "").strip()
        with OrmSession(engine) as db:
            categories = db.execute(select(Category).order_by(Category.name)).scalars().all()
            stmt = select(Product)
            if q:
                like = f"%{q}%"
                stmt = stmt.where((Product.title.ilike(like)) | (Product.short_description.ilike(like)))
            if cat:
                stmt = stmt.join(Category).where(Category.slug == cat)
            products = db.execute(stmt.order_by(Product.id.desc())).scalars().all()
        return render_template("catalog.html", products=products, categories=categories, active_cat=cat, q=q)

    @app.route("/p/<int:pid>")
    def product_detail(pid):
        with OrmSession(engine) as db:
            p = db.get(Product, pid)
            if not p:
                abort(404)
            img = db.execute(select(ProductImage).where(ProductImage.product_id==pid, ProductImage.is_primary==True).order_by(ProductImage.sort_order)).scalars().first()
        return render_template("product_detail.html", product=p, image=img)

    # -------- Cart --------
    def get_cart():
        return session.setdefault("cart", {})

    def save_cart(cart):
        session["cart"] = cart
        session.modified = True

    @app.route("/add-to-cart/<int:pid>", methods=["POST"])
    def add_to_cart(pid):
        qty = max(1, int(request.form.get("qty", 1)))
        cart = get_cart()
        cart[str(pid)] = cart.get(str(pid), 0) + qty
        save_cart(cart)
        flash("პროდუქტი კალათაში დაემატა")
        return redirect(request.referrer or url_for("catalog"))

    @app.route("/cart")
    def view_cart():
        cart = get_cart()
        items = []
        subtotal = 0.0
        with OrmSession(engine) as db:
            for pid, qty in cart.items():
                p = db.get(Product, int(pid))
                if not p:
                    continue
                price = float(p.ge_target_price_eur or 0)
                line_total = price * qty
                subtotal += line_total
                items.append({"product": p, "qty": qty, "line_total": line_total})
        return render_template("cart.html", items=items, subtotal=subtotal)

    @app.route("/cart/update", methods=["POST"])
    def update_cart():
        cart = {}
        for key, val in request.form.items():
            if key.startswith("qty_"):
                pid = key.split("_", 1)[1]
                try:
                    qty = int(val)
                except ValueError:
                    qty = 1
                if qty > 0:
                    cart[pid] = qty
        save_cart(cart)
        flash("კალათა განახლდა")
        return redirect(url_for("view_cart"))

    @app.route("/cart/remove/<int:pid>", methods=["POST"])
    def remove_from_cart(pid):
        cart = get_cart()
        cart.pop(str(pid), None)
        save_cart(cart)
        flash("პროდუქტი წაიშალა კალათიდან")
        return redirect(url_for("view_cart"))

    # -------- Auth --------
    from wtforms import StringField, PasswordField, SubmitField
    from wtforms.validators import DataRequired, Email, Length
    from flask_wtf import FlaskForm

    class RegisterForm(FlaskForm):
        class Meta: csrf = False
        email = StringField("Email", validators=[DataRequired(), Email()])
        password = PasswordField("Password", validators=[DataRequired(), Length(min=6)])
        submit = SubmitField("Register")

    class LoginForm(FlaskForm):
        class Meta: csrf = False
        email = StringField("Email", validators=[DataRequired(), Email(check_deliverability=False)])
        password = PasswordField("Password", validators=[DataRequired()])
        submit = SubmitField("Login")

    @app.route("/register", methods=["GET","POST"])
    def register():
        form = RegisterForm()
        if request.method == "POST" and form.validate_on_submit():
            with OrmSession(engine) as db:
                if db.execute(select(User).where(User.email==form.email.data.lower())).scalar_one_or_none():
                    flash("მომხმარებელი ასეთი ელ-ფოსტით უკვე არსებობს")
                    return redirect(url_for("register"))
                u = User(email=form.email.data.lower(), password_hash=generate_password_hash(form.password.data), is_admin=False)
                db.add(u); db.flush()
                # create customer row linked to user
                c = Customer(user_id=u.id, user_ref=f"auth:{u.id}", name=form.email.data.split('@')[0], email=form.email.data.lower())
                db.add(c); db.commit()
                flash("რეგისტრაცია წარმატებულია. შეხვედი სისტემაში.")
                login_user(UserObj(u))
                return redirect(url_for("home"))
        return render_template("register.html", form=form)

    @app.route("/login", methods=["GET","POST"])
    def login():
        form = LoginForm()
        if request.method == "POST":
            email = request.form.get("email","").strip().lower()
            pwd = request.form.get("password","")
            with OrmSession(engine) as db:
                u = db.execute(select(User).where(User.email==email)).scalar_one_or_none()
            ok = (u is not None and check_password_hash(u.password_hash, pwd))
            if not ok:
                flash("არასწორი ელ-ფოსტა ან პაროლი")
                return render_template("login.html", form=form), 401
            login_user(UserObj(u))
            flash("შესვლა წარმატებულია")
            return redirect(url_for("home"))
        return render_template("login.html", form=form)

    @app.route("/logout")
    @login_required
    def logout():
        logout_user()
        flash("გამოსვლა წარმატებით")
        return redirect(url_for("home"))

    # Debug route to list routes
    @app.route("/__routes")
    def __routes():
        return {"routes": [str(r) for r in app.url_map.iter_rules()]}

    return app

app = create_app()
