from pathlib import Path
from flask import Flask, render_template, request, send_from_directory
from .extensions import db, login_manager, csrf, migrate
from .models import Category, Product, SiteSetting
from config import Config


def create_app(config_object=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_object)
    app.config.setdefault("JSON_SORT_KEYS", False)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "info"
    csrf.init_app(app)
    migrate.init_app(app, db)

    from .blueprints.main.routes import main_bp
    from .blueprints.auth.routes import auth_bp
    from .blueprints.shop.routes import shop_bp
    from .blueprints.account.routes import account_bp
    from .blueprints.notifications.routes import notifications_bp
    from .blueprints.applications.routes import applications_bp
    from .blueprints.transactions.routes import transactions_bp
    from .blueprints.admin.routes import admin_bp
    for bp in (main_bp, auth_bp, shop_bp, account_bp, notifications_bp, applications_bp, transactions_bp, admin_bp):
        app.register_blueprint(bp)

    from .helpers import money, cart_count
    @app.context_processor
    def inject_globals():
        from .models import Category, Notification, SiteSetting
        unread = 0
        if getattr(request, "endpoint", None):
            from flask_login import current_user
            if current_user.is_authenticated:
                unread = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        from datetime import datetime, timezone
        from zoneinfo import ZoneInfo
        local_zone = ZoneInfo(app.config.get("TIMEZONE", "Africa/Lagos"))
        local_now = datetime.now(local_zone)
        def local_time(value):
            if value is None:
                return None
            if value.tzinfo is None:
                value = value.replace(tzinfo=timezone.utc)
            return value.astimezone(local_zone)
        return {
            "now_year": local_now.year,
            "now_date": local_now.date().isoformat(),
            "local_time": local_time,
            "money": money,
            "cart_count": cart_count,
            "nav_categories": Category.query.order_by(Category.sort_order).all(),
            "unread_notifications": unread,
            "business_name": app.config["BUSINESS_NAME"],
            "site_settings": {row.key: row.value for row in SiteSetting.query.all()},
        }

    @app.route("/media/<path:filename>")
    def uploaded_media(filename):
        """Serve uploaded files from the configured upload directory.

        On Vercel this points to temporary /tmp storage; use object storage for
        uploads that must survive function restarts or be shared across instances.
        """
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    @app.errorhandler(403)
    def forbidden(_):
        return render_template("errors/error.html", code=403, message="You do not have permission to view that page."), 403

    @app.errorhandler(404)
    def not_found(_):
        return render_template("errors/error.html", code=404, message="The page you are looking for could not be found."), 404

    @app.errorhandler(413)
    def too_large(_):
        return render_template("errors/error.html", code=413, message="That file is too large. Please choose a smaller image."), 413

    with app.app_context():
        db.create_all()
        seed_demo_catalogue()

    return app


def seed_demo_catalogue():
    from decimal import Decimal
    categories = [
        ("Cakes", "cakes", "Celebration cakes made personal.", "pink-celebration-cake.jpg"),
        ("Small Chops", "small-chops", "Bites and party-ready treats.", "patisserie-display.jpg"),
        ("Surprise Packages", "surprise-packages", "Thoughtful surprises for memorable moments.", "cake-gallery.jpg"),
        ("Gift Boxes", "gift-boxes", "Curated gifts, wrapped with care.", "gold-butterfly-cake.jpg"),
        ("Money Bouquets", "money-bouquets", "A creative way to make a celebration memorable.", "pink-celebration-cake.jpg"),
        ("Customised Gifts", "customised-gifts", "Personalised details for your special person.", "blue-birthday-cake.jpg"),
    ]
    for i, (name, slug, desc, image) in enumerate(categories):
        if not Category.query.filter_by(slug=slug).first():
            db.session.add(Category(name=name, slug=slug, description=desc, image=image, sort_order=i))
    db.session.flush()
    products = [
        ("Elegant Pink Celebration Cake", "elegant-pink-celebration-cake", "cakes", "A soft pink celebration cake with piped buttercream details. Confirm size, flavour and inscription before ordering.", "28000", "pink-celebration-cake.jpg", True),
        ("Chocolate Drip Celebration Cake", "chocolate-drip-celebration-cake", "cakes", "A classic chocolate drip finish for birthdays and celebrations. Final design can be customised.", "32000", "chocolate-drip-cake.jpg", True),
        ("Blue Ribbon Birthday Cake", "blue-ribbon-birthday-cake", "cakes", "A clean white-and-blue buttercream design. Select your preferred size and message.", "26000", "blue-birthday-cake.jpg", True),
        ("Gold Butterfly Cake", "gold-butterfly-cake", "cakes", "Elegant white cake styling with gold accents and butterfly details.", "35000", "gold-butterfly-cake.jpg", True),
        ("Chocolate Cake Slice", "chocolate-cake-slice", "cakes", "A rich-looking chocolate cake slice for a personal treat.", "3500", "chocolate-cake-slice.jpg", False),
        ("Strawberry Cream Celebration Cake", "strawberry-cream-celebration-cake", "cakes", "A cream-finished cake with chocolate-dipped strawberry styling.", "30000", "strawberry-cream-cake.jpg", True),
        ("Small Chops Party Selection", "small-chops-party-selection", "small-chops", "A sample party selection. Request quantity and assortment for a final quote.", "18000", "patisserie-display.jpg", True),
        ("Birthday Surprise Package", "birthday-surprise-package", "surprise-packages", "A sample celebration package concept. Contents are confirmed with the customer before payment.", "25000", "cake-gallery.jpg", True),
        ("Thoughtful Gift Box", "thoughtful-gift-box", "gift-boxes", "A curated gift-box concept with optional personal message card.", "22000", "gold-butterfly-cake.jpg", False),
        ("Custom Celebration Gift", "custom-celebration-gift", "customised-gifts", "A personalised gift concept. Send your reference and preferred budget for confirmation.", "15000", "blue-birthday-cake.jpg", False),
        ("Money Bouquet Arrangement", "money-bouquet-arrangement", "money-bouquets", "Starting estimate for arrangement only. Cash value and materials must be confirmed separately.", "45000", "pink-celebration-cake.jpg", False),
    ]
    for name, slug, cat_slug, desc, price, image, featured in products:
        if not Product.query.filter_by(slug=slug).first():
            category = Category.query.filter_by(slug=cat_slug).first()
            db.session.add(Product(category_id=category.id, name=name, slug=slug, description=desc,
                                   price=Decimal(price), image=image, is_featured=featured, is_available=True))
    db.session.commit()
