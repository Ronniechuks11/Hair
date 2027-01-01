from datetime import timedelta
import secrets
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, session
from flask_login import login_user, logout_user, current_user
from ...extensions import db
from ...models import User, PasswordResetToken, Cart, CartItem
from ...models import utcnow

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("account.dashboard"))
    if request.method == "POST":
        name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        opt_in = request.form.get("marketing_opt_in") == "on"
        accepted_terms = request.form.get("accept_terms") == "on"
        if len(name) < 2 or "@" not in email or len(password) < 8:
            flash("Enter a name, valid email and password with at least 8 characters.", "error")
        elif not accepted_terms:
            flash("Please accept the terms and privacy notice before creating an account.", "error")
        elif password != confirm:
            flash("The passwords do not match.", "error")
        elif User.query.filter_by(email=email).first():
            flash("An account with that email already exists. Please sign in.", "error")
        else:
            user = User(full_name=name, email=email, phone=phone, marketing_opt_in=opt_in, role="customer")
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Your account is ready. Welcome to Hairah Cake & More.", "success")
            return redirect(url_for("account.dashboard"))
    return render_template("auth/form.html", mode="register")

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("account.dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and user.is_active_account and user.check_password(password):
            login_user(user, remember=request.form.get("remember") == "on")
            # Preserve a guest's shopping bag when they sign in at checkout.
            guest_key = session.get("cart_key")
            guest_cart = Cart.query.filter_by(session_key=guest_key).first() if guest_key else None
            if guest_cart:
                user_cart = Cart.query.filter_by(user_id=user.id).first()
                if not user_cart:
                    user_cart = Cart(user_id=user.id)
                    db.session.add(user_cart)
                    db.session.flush()
                for guest_item in list(guest_cart.items):
                    existing = CartItem.query.filter_by(
                        cart_id=user_cart.id,
                        product_id=guest_item.product_id,
                        selected_options=guest_item.selected_options or ""
                    ).first()
                    if existing:
                        existing.quantity = min(20, existing.quantity + guest_item.quantity)
                        db.session.delete(guest_item)
                    else:
                        guest_item.cart_id = user_cart.id
                db.session.delete(guest_cart)
                session.pop("cart_key", None)
                db.session.commit()
            flash("Welcome back.", "success")
            next_url = request.args.get("next") or request.form.get("next")
            if next_url and next_url.startswith("/") and not next_url.startswith("//"):
                return redirect(next_url)
            return redirect(url_for("admin.dashboard") if user.is_admin else url_for("account.dashboard"))
        flash("Email or password is incorrect.", "error")
    return render_template("auth/form.html", mode="login")

@auth_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    """Dedicated administrator sign-in, visually isolated from customer login."""
    if current_user.is_authenticated and current_user.is_admin:
        return redirect(url_for("admin.dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and user.is_admin and user.is_active_account and user.check_password(password):
            login_user(user, remember=request.form.get("remember") == "on")
            flash("Welcome to the Hairah administration studio.", "success")
            next_url = request.args.get("next") or request.form.get("next")
            if next_url and next_url.startswith("/") and not next_url.startswith("//"):
                return redirect(next_url)
            return redirect(url_for("admin.dashboard"))
        flash("Administrator email or password is incorrect.", "error")
    return render_template("auth/form.html", mode="login", admin_login=True)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("main.index"))

@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    reset_link = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = User.query.filter_by(email=email).first()
        # Do not reveal whether an account exists. In local development only, show the reset link.
        flash("If that email belongs to an account, a reset link has been prepared.", "info")
        if user and current_app.debug:
            token = secrets.token_urlsafe(32)
            db.session.add(PasswordResetToken(user_id=user.id, token=token, expires_at=utcnow() + timedelta(hours=1)))
            db.session.commit()
            reset_link = url_for("auth.reset_password", token=token, _external=True)
    return render_template("auth/forgot.html", reset_link=reset_link)

@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    record = PasswordResetToken.query.filter_by(token=token, used=False).first_or_404()
    if record.expires_at < utcnow():
        flash("That reset link has expired. Please request another.", "error")
        return redirect(url_for("auth.forgot_password"))
    if request.method == "POST":
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        if len(password) < 8 or password != confirm:
            flash("Use at least 8 characters and make sure both password fields match.", "error")
        else:
            record.user.set_password(password)
            record.used = True
            db.session.commit()
            flash("Password updated. You can now sign in.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/form.html", mode="reset")
