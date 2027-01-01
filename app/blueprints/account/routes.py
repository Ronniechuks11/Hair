from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from sqlalchemy import desc
from ...extensions import db
from ...models import Order, Notification, Address, WishlistItem, Product

account_bp = Blueprint("account", __name__)

@account_bp.route("/account")
@login_required
def dashboard():
    orders = Order.query.filter_by(user_id=current_user.id).order_by(desc(Order.created_at)).limit(5).all()
    wishlist = WishlistItem.query.filter_by(user_id=current_user.id).count()
    unread = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return render_template("account/dashboard.html", orders=orders, wishlist_count=wishlist, unread=unread)

@account_bp.route("/account/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        name = request.form.get("full_name", "").strip()
        phone = request.form.get("phone", "").strip()
        if len(name) < 2:
            flash("Please enter your full name.", "error")
        else:
            current_user.full_name = name
            current_user.phone = phone
            current_user.marketing_opt_in = request.form.get("marketing_opt_in") == "on"
            db.session.commit()
            flash("Your profile has been updated.", "success")
            return redirect(url_for("account.profile"))
    addresses = Address.query.filter_by(user_id=current_user.id).all()
    return render_template("account/profile.html", addresses=addresses)

@account_bp.route("/account/address", methods=["POST"])
@login_required
def add_address():
    recipient = request.form.get("recipient_name", "").strip()
    phone = request.form.get("phone", "").strip()
    address = request.form.get("address", "").strip()
    if not recipient or not phone or len(address) < 8:
        flash("Complete all address fields before saving.", "error")
    else:
        row = Address(user_id=current_user.id, recipient_name=recipient, phone=phone, address=address,
                      label=request.form.get("label", "Home")[:50])
        db.session.add(row)
        db.session.commit()
        flash("Delivery address saved.", "success")
    return redirect(url_for("account.profile"))

@account_bp.route("/account/wishlist")
@login_required
def wishlist():
    items = WishlistItem.query.filter_by(user_id=current_user.id).all()
    return render_template("account/wishlist.html", items=items)

@account_bp.route("/account/wishlist/toggle/<int:product_id>", methods=["POST"])
@login_required
def toggle_wishlist(product_id):
    Product.query.get_or_404(product_id)
    item = WishlistItem.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if item:
        db.session.delete(item)
        flash("Removed from your wishlist.", "info")
    else:
        db.session.add(WishlistItem(user_id=current_user.id, product_id=product_id))
        flash("Saved to your wishlist.", "success")
    db.session.commit()
    return redirect(request.referrer or url_for("account.wishlist"))

@account_bp.route("/account/orders/<int:order_id>")
@login_required
def order_detail(order_id):
    order = Order.query.filter_by(id=order_id, user_id=current_user.id).first_or_404()
    return render_template("account/order_detail.html", order=order)
