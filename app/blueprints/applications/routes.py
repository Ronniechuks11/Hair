from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user
from werkzeug.utils import secure_filename
from pathlib import Path
from ...extensions import db
from ...models import CustomOrderApplication

applications_bp = Blueprint("applications", __name__)
ALLOWED = {"jpg", "jpeg", "png", "webp"}

@applications_bp.route("/custom-order", methods=["GET", "POST"])
def custom_order():
    if request.method == "POST":
        name = request.form.get("customer_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        if not name or "@" not in email or not phone or not category or len(description) < 10:
            flash("Please complete the required fields. Describe your idea in at least 10 characters.", "error")
            return render_template("applications/custom_order.html")
        image_path = ""
        file = request.files.get("reference_image")
        if file and file.filename:
            ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
            if ext not in ALLOWED:
                flash("Reference images must be JPG, PNG or WEBP.", "error")
                return render_template("applications/custom_order.html")
            import secrets
            filename = secure_filename(f"reference-{secrets.token_hex(8)}.{ext}")
            file.save(Path(__import__('flask').current_app.config["UPLOAD_FOLDER"]) / filename)
            image_path = f"uploads/{filename}"
        budget_value = request.form.get("budget", "").strip()
        try:
            budget = Decimal(budget_value) if budget_value else None
            if budget is not None and budget < 0: raise InvalidOperation
        except (InvalidOperation, ValueError):
            flash("Enter a valid budget amount.", "error")
            return render_template("applications/custom_order.html")
        application = CustomOrderApplication(
            user_id=current_user.id if current_user.is_authenticated else None,
            customer_name=name, email=email, phone=phone, category=category,
            description=description, preferred_design=request.form.get("preferred_design", "").strip(),
            reference_image=image_path, requested_date=request.form.get("requested_date", "").strip(), budget=budget)
        db.session.add(application)
        db.session.commit()
        flash(f"Your request has been submitted. Reference: {application.reference}", "success")
        return redirect(url_for("main.index"))
    return render_template("applications/custom_order.html")
