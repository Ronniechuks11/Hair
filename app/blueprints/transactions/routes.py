from datetime import datetime, timedelta
from flask import Blueprint, render_template, request
from flask_login import login_required, current_user
from ...models import Transaction, Order

transactions_bp = Blueprint("transactions", __name__)

@transactions_bp.route("/transactions")
@login_required
def index():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    start = request.args.get("from", "").strip()
    end = request.args.get("to", "").strip()
    sort = request.args.get("sort", "newest")
    query = Transaction.query.filter_by(user_id=current_user.id)
    if q:
        query = query.filter((Transaction.reference.ilike(f"%{q}%")) | Transaction.order.has(Order.order_number.ilike(f"%{q}%")))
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
    ordering = Transaction.created_at.asc() if sort == "oldest" else Transaction.created_at.desc()
    rows = query.order_by(ordering).all()
    return render_template("transactions/index.html", transactions=rows, q=q, status=status, start=start, end=end, sort=sort)

@transactions_bp.route("/transactions/<int:transaction_id>")
@login_required
def detail(transaction_id):
    row = Transaction.query.filter_by(id=transaction_id, user_id=current_user.id).first_or_404()
    return render_template("transactions/detail.html", transaction=row)

@transactions_bp.route("/transactions/<int:transaction_id>/receipt")
@login_required
def receipt(transaction_id):
    row = Transaction.query.filter_by(id=transaction_id, user_id=current_user.id).first_or_404()
    return render_template("transactions/receipt.html", transaction=row)
