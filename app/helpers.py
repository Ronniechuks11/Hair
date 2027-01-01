from decimal import Decimal, InvalidOperation
from functools import wraps
from flask import abort, flash, redirect, url_for
from flask_login import current_user
from .extensions import db
from .models import Cart, CartItem, Notification, AdminActivityLog


def money(value):
    try:
        amount = Decimal(str(value or 0))
    except (InvalidOperation, TypeError):
        amount = Decimal("0.00")
    return f"₦{amount:,.0f}"


def admin_required(fn):
    @wraps(fn)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.admin_login", next=request_path()))
        if not current_user.is_admin:
            abort(403)
        return fn(*args, **kwargs)
    return decorated


def request_path():
    from flask import request
    return request.full_path


def get_cart():
    from flask import session
    if current_user.is_authenticated:
        cart = Cart.query.filter_by(user_id=current_user.id).first()
        if not cart:
            cart = Cart(user_id=current_user.id)
            db.session.add(cart)
            db.session.commit()
        return cart
    key = session.get("cart_key")
    if not key:
        import secrets
        key = secrets.token_urlsafe(24)
        session["cart_key"] = key
    cart = Cart.query.filter_by(session_key=key).first()
    if not cart:
        cart = Cart(session_key=key)
        db.session.add(cart)
        db.session.commit()
    return cart


def cart_count():
    from flask import g
    if not hasattr(g, "cart_count_value"):
        cart_obj = get_cart()
        g.cart_count_value = sum(item.quantity for item in cart_obj.items)
    return g.cart_count_value


def notify(user_id, title, message, category="system"):
    db.session.add(Notification(user_id=user_id, title=title, message=message, category=category))


def log_admin(admin_id, action, detail=""):
    db.session.add(AdminActivityLog(admin_id=admin_id, action=action, detail=detail))
