from decimal import Decimal, InvalidOperation
from datetime import datetime, timedelta
from pathlib import Path
from werkzeug.utils import secure_filename
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, abort
from flask_login import current_user
from sqlalchemy import desc, or_
from ...extensions import db
from ...models import (Product, Category, Order, User, Transaction, CustomOrderApplication,
                       AdminActivityLog, SiteSetting, OrderItem, Notification, Review)
from ...helpers import admin_required, log_admin, notify

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")
ALLOWED = {"jpg", "jpeg", "png", "webp"}

@admin_bp.route("/")
@admin_required
def dashboard():
    stats = {
        "orders": Order.query.count(),
        "pending_orders": Order.query.filter(Order.status.in_(["received", "awaiting_confirmation", "awaiting_payment"])).count(),
        "completed_orders": Order.query.filter_by(status="delivered").count(),
        "customers": User.query.filter_by(role="customer").count(),
        "products": Product.query.count(),
        "applications": CustomOrderApplication.query.filter_by(status="pending").count(),
        "transactions": Transaction.query.count(),
    }
    recent_orders = Order.query.order_by(desc(Order.created_at)).limit(6).all()
    recent_transactions = Transaction.query.order_by(desc(Transaction.created_at)).limit(6).all()
    months = []
    order_counts = []
    from sqlalchemy import func
    from sqlalchemy.sql import extract
    # Last six calendar buckets, with actual local database records.
    for month in range(1, 13):
        count = db.session.query(func.count(Order.id)).filter(extract("month", Order.created_at) == month).scalar() or 0
        months.append(str(month))
        order_counts.append(int(count))
    return render_template("admin/dashboard.html", stats=stats, recent_orders=recent_orders,
                           recent_transactions=recent_transactions, chart_months=months, chart_values=order_counts)

@admin_bp.route("/products")
@admin_required
def products():
    q = request.args.get("q", "").strip()
    query = Product.query
    if q:
        query = query.filter(Product.name.ilike(f"%{q}%"))
    rows = query.order_by(desc(Product.created_at)).all()
    return render_template("admin/products.html", products=rows, q=q)

@admin_bp.route("/products/new", methods=["GET", "POST"])
@admin_required
def product_new():
    return product_form(None)

@admin_bp.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
@admin_required
def product_edit(product_id):
    return product_form(Product.query.get_or_404(product_id))


def product_form(product):
    categories = Category.query.order_by(Category.sort_order).all()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        slug = request.form.get("slug", "").strip().lower().replace(" ", "-")
        description = request.form.get("description", "").strip()
        try:
            price = Decimal(request.form.get("price", "0").replace(",", ""))
            category_id = int(request.form.get("category_id", "0"))
            if price < 0: raise InvalidOperation
        except (InvalidOperation, ValueError):
            flash("Enter a valid price and choose a category.", "error")
            return render_template("admin/product_form.html", product=product, categories=categories)
        category = Category.query.get(category_id)
        if not name or not slug or not category:
            flash("Product name, URL slug and category are required.", "error")
            return render_template("admin/product_form.html", product=product, categories=categories)
        collision = Product.query.filter_by(slug=slug).first()
        if collision and (not product or collision.id != product.id):
            flash("That product URL slug is already in use.", "error")
            return render_template("admin/product_form.html", product=product, categories=categories)
        if not product:
            product = Product(name=name, slug=slug, category_id=category_id, description=description, price=price)
            db.session.add(product)
        else:
            product.name, product.slug, product.category_id = name, slug, category_id
            product.description, product.price = description, price
        product.is_available = request.form.get("is_available") == "on"
        product.is_featured = request.form.get("is_featured") == "on"
        try:
            stock = request.form.get("stock_quantity", "").strip()
            product.stock_quantity = int(stock) if stock else None
        except ValueError:
            product.stock_quantity = None
        file = request.files.get("image")
        if file and file.filename:
            ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
            if ext not in ALLOWED:
                flash("Product image must be JPG, PNG or WEBP.", "error")
                return render_template("admin/product_form.html", product=product, categories=categories)
            import secrets
            filename = secure_filename(f"product-{secrets.token_hex(8)}.{ext}")
            file.save(Path(current_app.config["UPLOAD_FOLDER"]) / filename)
            product.image = f"uploads/{filename}"
        db.session.flush()
        log_admin(current_user.id, "Product saved", product.name)
        db.session.commit()
        flash("Product saved successfully.", "success")
        return redirect(url_for("admin.products"))
    return render_template("admin/product_form.html", product=product, categories=categories)

@admin_bp.route("/products/<int:product_id>/delete", methods=["POST"])
@admin_required
def product_delete(product_id):
    product = Product.query.get_or_404(product_id)
    # Preserve historic order line items, but remove catalogue availability.
    product.is_available = False
    log_admin(current_user.id, "Product archived", product.name)
    db.session.commit()
    flash("Product is now hidden from the public shop. Existing orders are preserved.", "info")
    return redirect(url_for("admin.products"))

@admin_bp.route("/orders")
@admin_required
def orders():
    q = request.args.get("q", "").strip()
    query = Order.query
    if q:
        query = query.filter(or_(Order.order_number.ilike(f"%{q}%"), Order.delivery_address.ilike(f"%{q}%")))
    return render_template("admin/orders.html", orders=query.order_by(desc(Order.created_at)).all(), q=q)

@admin_bp.route("/orders/<int:order_id>", methods=["GET", "POST"])
@admin_required
def order_detail(order_id):
    order = Order.query.get_or_404(order_id)
    if request.method == "POST":
        valid = {"received", "awaiting_confirmation", "awaiting_payment", "payment_confirmed", "preparing", "ready", "dispatched", "delivered", "cancelled"}
        status = request.form.get("status", "")
        payment_status = request.form.get("payment_status", "")
        if status in valid:
            order.status = status
        if payment_status in {"pending", "successful", "failed", "refunded", "cancelled"}:
            order.payment_status = payment_status
            if order.transactions:
                order.transactions[-1].status = payment_status
        log_admin(current_user.id, "Order updated", f"{order.order_number}: {order.status}; payment {order.payment_status}")
        notify(order.user_id, "Order status updated", f"Your order {order.order_number} is now: {order.status.replace('_', ' ').title()}.", "order")
        db.session.commit()
        flash("Order details updated.", "success")
        return redirect(url_for("admin.order_detail", order_id=order.id))
    return render_template("admin/order_detail.html", order=order)

@admin_bp.route("/applications")
@admin_required
def applications():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    query = CustomOrderApplication.query
    if q:
        query = query.filter(or_(CustomOrderApplication.customer_name.ilike(f"%{q}%"), CustomOrderApplication.reference.ilike(f"%{q}%"), CustomOrderApplication.email.ilike(f"%{q}%")))
    if status in {"pending", "approved", "rejected", "converted"}:
        query = query.filter_by(status=status)
    rows = query.order_by(desc(CustomOrderApplication.created_at)).all()
    totals = {key: CustomOrderApplication.query.filter_by(status=key).count() for key in ("pending", "approved", "rejected", "converted")}
    return render_template("admin/applications.html", applications=rows, totals=totals, q=q, status=status)

@admin_bp.route("/applications/<int:application_id>", methods=["POST"])
@admin_required
def application_update(application_id):
    app = CustomOrderApplication.query.get_or_404(application_id)
    action = request.form.get("action", "")
    app.admin_note = request.form.get("admin_note", "").strip()
    if action in {"approved", "rejected"}:
        app.status = action
        if app.user_id:
            notify(app.user_id, "Custom request reviewed", f"Your request {app.reference} has been {action}.", "application")
        log_admin(current_user.id, "Custom application reviewed", f"{app.reference}: {action}")
    elif action == "convert" and not app.converted_order_id:
        # Creates a draft-like order for admin follow-up; no transaction or payment success is recorded.
        from decimal import Decimal
        estimate = app.budget if app.budget is not None else Decimal("0.00")
        order = Order(order_number="HCM-" + __import__('secrets').token_hex(4).upper(),
                      user_id=app.user_id, status="awaiting_confirmation", payment_status="pending",
                      subtotal=estimate, delivery_fee=Decimal("0.00"), total=estimate,
                      delivery_method="delivery", delivery_address=f"Contact customer: {app.phone}",
                      requested_date=app.requested_date, customer_note=f"Converted from {app.reference}. {app.description}") if app.user_id else None
        if order:
            db.session.add(order)
            db.session.flush()
            db.session.add(OrderItem(order_id=order.id, product_name=f"Custom request: {app.category}", unit_price=estimate, quantity=1, selected_options=app.preferred_design))
            app.converted_order_id = order.id
            app.status = "converted"
            notify(app.user_id, "Custom request converted", f"Your request {app.reference} is now attached to order {order.order_number}. The team will confirm the quote.", "application")
            log_admin(current_user.id, "Custom request converted to order", app.reference)
        else:
            flash("This request was submitted without an account. Ask the customer to register before converting it into an account order.", "warning")
    db.session.commit()
    flash("Application updated.", "success")
    return redirect(url_for("admin.applications"))

@admin_bp.route("/transactions")
@admin_required
def transactions():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    start = request.args.get("from", "").strip()
    end = request.args.get("to", "").strip()
    query = Transaction.query
    if q:
        query = query.filter(or_(Transaction.reference.ilike(f"%{q}%"), Transaction.provider_reference.ilike(f"%{q}%"), Transaction.order.has(Order.order_number.ilike(f"%{q}%"))))
    if status in {"pending", "successful", "failed", "refunded", "cancelled"}:
        query = query.filter_by(status=status)
    try:
        if start:
            query = query.filter(Transaction.created_at >= datetime.strptime(start, "%Y-%m-%d"))
    except ValueError:
        start = ""
    try:
        if end:
            query = query.filter(Transaction.created_at < datetime.strptime(end, "%Y-%m-%d") + timedelta(days=1))
    except ValueError:
        end = ""
    return render_template("admin/transactions.html", transactions=query.order_by(desc(Transaction.created_at)).all(), q=q, status=status, start=start, end=end)

@admin_bp.route("/transactions/<int:transaction_id>", methods=["POST"])
@admin_required
def transaction_update(transaction_id):
    row = Transaction.query.get_or_404(transaction_id)
    status = request.form.get("status", "")
    if status not in {"pending", "successful", "failed", "refunded", "cancelled"}:
        flash("Invalid transaction status.", "error")
    else:
        row.status = status
        if row.order:
            row.order.payment_status = status
        row.provider_reference = request.form.get("provider_reference", "").strip()
        log_admin(current_user.id, "Transaction status updated", f"{row.reference}: {status}")
        if row.user_id:
            notify(row.user_id, "Payment status updated", f"Transaction {row.reference}: {status.title()}.", "payment")
        db.session.commit()
        flash("Transaction record updated. This does not issue a real payment or refund.", "success")
    return redirect(url_for("admin.transactions"))

@admin_bp.route("/customers")
@admin_required
def customers():
    q = request.args.get("q", "").strip()
    query = User.query.filter_by(role="customer")
    if q:
        query = query.filter(or_(User.full_name.ilike(f"%{q}%"), User.email.ilike(f"%{q}%"), User.phone.ilike(f"%{q}%")))
    return render_template("admin/customers.html", customers=query.order_by(desc(User.created_at)).all(), q=q)

@admin_bp.route("/settings", methods=["GET", "POST"])
@admin_required
def settings():
    keys = ["business_phone", "business_email", "whatsapp_number", "business_address", "instagram_url", "delivery_note", "pickup_note"]
    if request.method == "POST":
        for key in keys:
            row = SiteSetting.query.filter_by(key=key).first()
            if not row:
                row = SiteSetting(key=key)
                db.session.add(row)
            row.value = request.form.get(key, "").strip()
        log_admin(current_user.id, "Business settings updated", "Contact and policy placeholders")
        db.session.commit()
        flash("Business settings saved.", "success")
        return redirect(url_for("admin.settings"))
    data = {r.key: r.value for r in SiteSetting.query.filter(SiteSetting.key.in_(keys)).all()}
    return render_template("admin/settings.html", settings=data)

@admin_bp.route("/reviews")
@admin_required
def reviews():
    rows = Review.query.order_by(desc(Review.created_at)).all()
    return render_template("admin/reviews.html", reviews=rows)

@admin_bp.route("/reviews/<int:review_id>/toggle", methods=["POST"])
@admin_required
def review_toggle(review_id):
    review = Review.query.get_or_404(review_id)
    review.is_approved = not review.is_approved
    log_admin(current_user.id, "Review approval changed", str(review.id))
    db.session.commit()
    flash("Review visibility updated.", "success")
    return redirect(url_for("admin.reviews"))
