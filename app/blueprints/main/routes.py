from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, Response
from sqlalchemy import desc
from ...extensions import db
from ...models import Product, Category, Review, NewsletterSubscriber, ContactMessage

main_bp = Blueprint("main", __name__)

OFFICIAL_DESCRIPTION = ("Hairah Cake & More\n\nWe make beautiful cakes, delicious small chops, surprise packages, gift boxes, "
                       "money bouquets and customised gifts for your special moments.\n\n"
                       "Whether it's a birthday, wedding, anniversary or you just want to surprise someone, "
                       "we've got something special for you.")

@main_bp.route("/")
def index():
    featured = Product.query.filter_by(is_featured=True, is_available=True).order_by(desc(Product.created_at)).limit(6).all()
    categories = Category.query.order_by(Category.sort_order).all()
    gallery = ["pink-celebration-cake.jpg", "chocolate-drip-cake.jpg", "blue-birthday-cake.jpg", "gold-butterfly-cake.jpg", "strawberry-cream-cake.jpg", "cake-gallery.jpg"]
    reviews = Review.query.filter_by(is_approved=True, is_sample=False).order_by(desc(Review.created_at)).limit(3).all()
    return render_template("main/home.html", featured=featured, categories=categories, gallery=gallery, reviews=reviews, official_description=OFFICIAL_DESCRIPTION)

@main_bp.route("/about")
def about():
    return render_template("main/about.html", official_description=OFFICIAL_DESCRIPTION)

@main_bp.route("/gallery")
def gallery():
    images = [
        ("Pink ribbon celebration cake", "pink-celebration-cake.jpg"),
        ("Chocolate drip cake", "chocolate-drip-cake.jpg"),
        ("Blue buttercream birthday cake", "blue-birthday-cake.jpg"),
        ("Gold butterfly celebration cake", "gold-butterfly-cake.jpg"),
        ("Strawberry cream cake", "strawberry-cream-cake.jpg"),
        ("Cake display inspiration", "cake-gallery.jpg"),
        ("Chocolate cake slice", "chocolate-cake-slice.jpg"),
        ("Patisserie display inspiration", "patisserie-display.jpg"),
    ]
    return render_template("main/gallery.html", images=images)

@main_bp.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        message = request.form.get("message", "").strip()
        if not name or "@" not in email or len(message) < 8:
            flash("Please provide your name, a valid email and a message of at least 8 characters.", "error")
        else:
            db.session.add(ContactMessage(name=name, email=email, message=message))
            db.session.commit()
            flash("Your enquiry has been saved. The business contact workflow is ready to be connected to an email service.", "success")
            return redirect(url_for("main.contact"))
    return render_template("main/contact.html")

@main_bp.route("/newsletter", methods=["POST"])
def newsletter():
    email = request.form.get("email", "").strip().lower()
    if "@" not in email:
        flash("Enter a valid email address to subscribe.", "error")
    elif not NewsletterSubscriber.query.filter_by(email=email).first():
        db.session.add(NewsletterSubscriber(email=email))
        db.session.commit()
        flash("You're on the newsletter list. Email delivery can be connected when the business mailbox is ready.", "success")
    else:
        flash("That email is already subscribed.", "info")
    return redirect(request.referrer or url_for("main.index"))

@main_bp.route("/sitemap.xml")
def sitemap():
    urls = [url_for("main.index", _external=True), url_for("shop.catalogue", _external=True), url_for("main.about", _external=True), url_for("main.gallery", _external=True), url_for("main.contact", _external=True)]
    urls += [url_for("shop.product_detail", slug=p.slug, _external=True) for p in Product.query.filter_by(is_available=True).all()]
    xml = "<?xml version='1.0' encoding='UTF-8'?>" + "<urlset xmlns='http://www.sitemaps.org/schemas/sitemap/0.9'>" + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>"
    return Response(xml, mimetype="application/xml")

@main_bp.route("/robots.txt")
def robots():
    return Response(f"User-agent: *\nAllow: /\nSitemap: {request.url_root.rstrip('/')}/sitemap.xml\n", mimetype="text/plain")

@main_bp.route("/policies/<slug>")
def policies(slug):
    pages = {
        "privacy": ("Privacy information", "This page is a launch placeholder. Hairah Cake & More must publish a reviewed privacy notice explaining the personal information collected, why it is collected, how it is used, how long it is retained, and how customers can contact the business about their information."),
        "terms": ("Terms and conditions", "This page is a launch placeholder. The business must finalise order acceptance, quotation, customisation, payment, fulfilment, cancellation and customer responsibilities before publication."),
        "refunds": ("Cancellation and refund policy", "This page is a launch placeholder. Hairah Cake & More must confirm its cancellation windows, custom-order rules, refund eligibility, timelines and payment-provider procedures before publication."),
    }
    page = pages.get(slug)
    if not page:
        from flask import abort
        abort(404)
    return render_template("main/policy.html", policy_title=page[0], policy_body=page[1])
