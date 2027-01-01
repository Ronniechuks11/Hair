import json
import secrets
from decimal import Decimal, InvalidOperation
from datetime import datetime, date
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from sqlalchemy import or_, asc, desc
from ...extensions import db
from ...models import Product, Category, CartItem, Order, OrderItem, Transaction
from ...helpers import get_cart, notify

shop_bp = Blueprint("shop", __name__)

@shop_bp.route("/shop")
def catalogue():
    query = request.args.get("q", "").strip()
    category_slug = request.args.get("category", "").strip()
    sort = request.args.get("sort", "featured")
    min_price = request.args.get("min_price", "").strip()
    max_price = request.args.get("max_price", "").strip()
    page = request.args.get("page", 1, type=int)
    products_query = Product.query.filter_by(is_available=True)
    try:
        if min_price:
            value = Decimal(min_price)
            if value >= 0:
                products_query = products_query.filter(Product.price >= value)
    except InvalidOperation:
        min_price = ""
    try:
        if max_price:
            value = Decimal(max_price)
            if value >= 0:
                products_query = products_query.filter(Product.price <= value)
    except InvalidOperation:
        max_price = ""
    if query:
        products_query = products_query.filter(or_(Product.name.ilike(f"%{query}%"), Product.description.ilike(f"%{query}%")))
    category = Category.query.filter_by(slug=category_slug).first() if category_slug else None
    if category:
        products_query = products_query.filter_by(category_id=category.id)
    if sort == "price-low": products_query = products_query.order_by(asc(Product.price))
    elif sort == "price-high": products_query = products_query.order_by(desc(Product.price))
    elif sort == "newest": products_query = products_query.order_by(desc(Product.created_at))
    else: products_query = products_query.order_by(desc(Product.is_featured), Product.name)
    pagination = products_query.paginate(page=page, per_page=9, error_out=False)
    return render_template("shop/catalogue.html", pagination=pagination, products=pagination.items, categories=Category.query.order_by(Category.sort_order).all(), active_category=category, q=query, sort=sort, min_price=min_price, max_price=max_price)

@shop_bp.route("/shop/category/<slug>")
def category(slug):
    return redirect(url_for("shop.catalogue", category=slug))

@shop_bp.route("/product/<slug>")
def product_detail(slug):
    product = Product.query.filter_by(slug=slug, is_available=True).first_or_404()
    related = Product.query.filter(Product.category_id == product.category_id, Product.id != product.id, Product.is_available == True).limit(3).all()
    return render_template("shop/product.html", product=product, related=related)

@shop_bp.route("/cart")
def cart():
    cart_obj = get_cart()
    return render_template("shop/cart.html", cart=cart_obj, subtotal=sum((item.product.price * item.quantity for item in cart_obj.items), Decimal("0.00")))

@shop_bp.route("/cart/add/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    product = Product.query.filter_by(id=product_id, is_available=True).first_or_404()
    try:
        quantity = max(1, min(20, int(request.form.get("quantity", 1))))
    except ValueError:
        quantity = 1
    options = {k: v.strip()[:120] for k, v in request.form.items() if k.startswith("option_") and v.strip()}
    cart_obj = get_cart()
    row = CartItem.query.filter_by(cart_id=cart_obj.id, product_id=product.id, selected_options=json.dumps(options, sort_keys=True)).first()
    if row:
        row.quantity = min(20, row.quantity + quantity)
    else:
        db.session.add(CartItem(cart_id=cart_obj.id, product_id=product.id, quantity=quantity, selected_options=json.dumps(options, sort_keys=True)))
    db.session.commit()
    flash(f"{product.name} was added to your cart.", "success")
    return redirect(request.referrer or url_for("shop.cart"))

@shop_bp.route("/cart/update/<int:item_id>", methods=["POST"])
def update_cart(item_id):
    cart_obj = get_cart()
    item = CartItem.query.filter_by(id=item_id, cart_id=cart_obj.id).first_or_404()
    try:
        quantity = int(request.form.get("quantity", 1))
    except ValueError:
        quantity = 1
    if quantity <= 0:
        db.session.delete(item)
    else:
        item.quantity = min(20, quantity)
    db.session.commit()
    flash("Your cart has been updated.", "success")
    return redirect(url_for("shop.cart"))

@shop_bp.route("/cart/remove/<int:item_id>", methods=["POST"])
def remove_cart_item(item_id):
    cart_obj = get_cart()
    item = CartItem.query.filter_by(id=item_id, cart_id=cart_obj.id).first_or_404()
    db.session.delete(item)
    db.session.commit()
    flash("Item removed from your cart.", "info")
    return redirect(url_for("shop.cart"))

@shop_bp.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    cart_obj = get_cart()
    if not cart_obj.items:
        flash("Your cart is empty.", "info")
        return redirect(url_for("shop.catalogue"))
    subtotal = sum((item.product.price * item.quantity for item in cart_obj.items), Decimal("0.00"))
    if request.method == "POST":
        delivery_method = request.form.get("delivery_method", "delivery")
        address = request.form.get("delivery_address", "").strip()
        requested_date = request.form.get("requested_date", "").strip()
        phone = request.form.get("phone", "").strip()
        note = request.form.get("customer_note", "").strip()
        payment_method = request.form.get("payment_method", "manual_confirmation")
        if len(phone) < 7:
            flash("Please enter a valid contact phone number so the business can confirm your order.", "error")
            return render_template("shop/checkout.html", cart=cart_obj, subtotal=subtotal)
        if requested_date:
            try:
                from zoneinfo import ZoneInfo
                local_today = datetime.now(ZoneInfo(current_app.config.get("TIMEZONE", "Africa/Lagos"))).date()
                # The requested date is a date-only value; preserve it without guessing a delivery time.
                parsed_date = date.fromisoformat(requested_date)
                if parsed_date < local_today:
                    raise ValueError
            except ValueError:
                flash("Choose a valid date that is not in the past.", "error")
                return render_template("shop/checkout.html", cart=cart_obj, subtotal=subtotal)
        current_user.phone = phone
        if delivery_method not in ("delivery", "pickup"):
            delivery_method = "delivery"
        if delivery_method == "delivery" and len(address) < 8:
            flash("Please enter a complete delivery address, or choose pickup.", "error")
            return render_template("shop/checkout.html", cart=cart_obj, subtotal=subtotal)
        # Delivery fee is 0 in this demo until Hairah confirms real logistics pricing.
        delivery_fee = Decimal("0.00")
        order = Order(order_number="HCM-" + secrets.token_hex(4).upper(), user_id=current_user.id,
                      subtotal=subtotal, delivery_fee=delivery_fee, total=subtotal + delivery_fee,
                      delivery_method=delivery_method, delivery_address=address if delivery_method == "delivery" else "Customer pickup - details to be confirmed",
                      requested_date=requested_date, customer_note=note,
                      payment_method="manual_confirmation" if payment_method not in ("manual_confirmation", "paystack_test") else payment_method)
        db.session.add(order)
        db.session.flush()
        for item in cart_obj.items:
            db.session.add(OrderItem(order_id=order.id, product_name=item.product.name, unit_price=item.product.price,
                                     quantity=item.quantity, selected_options=item.selected_options or ""))
        transaction = Transaction(user_id=current_user.id, order_id=order.id, amount=order.total,
                                  payment_method=order.payment_method, status="pending", is_test=True)
        db.session.add(transaction)
        notify(current_user.id, "Order received", f"Your order {order.order_number} has been received. The team will confirm availability and payment instructions.", "order")
        for item in list(cart_obj.items):
            db.session.delete(item)
        db.session.commit()
        return redirect(url_for("account.order_detail", order_id=order.id))
    return render_template("shop/checkout.html", cart=cart_obj, subtotal=subtotal)
