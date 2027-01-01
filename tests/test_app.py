from app.models import Product, Order, Transaction, CustomOrderApplication
from app.extensions import db


def login(client, email, password):
    return client.post('/login', data={'email': email, 'password': password}, follow_redirects=True)


def test_home_and_catalogue_render(client):
    home = client.get('/')
    shop = client.get('/shop')
    assert home.status_code == 200
    assert b'Hairah' in home.data
    assert shop.status_code == 200
    assert b'demonstration estimates' in shop.data or b'DEMO PRICE' in shop.data


def test_registration_and_login(client, app):
    response = client.post('/register', data={
        'full_name': 'A Demo Customer', 'email': 'new@example.test', 'phone': '08000000000',
        'password': 'safe-password-123', 'confirm_password': 'safe-password-123', 'accept_terms': 'on'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'Your Hairah space' in response.data or b'Recent orders' in response.data
    with app.app_context():
        from app.models import User
        user = User.query.filter_by(email='new@example.test').first()
        assert user is not None
        assert user.password_hash != 'safe-password-123'


def test_customer_cannot_access_admin(client, customer):
    login(client, 'customer@example.test', 'customer-pass-123')
    response = client.get('/admin/')
    assert response.status_code == 403


def test_admin_dashboard_requires_admin_and_loads_for_admin(client, admin):
    response = client.get('/admin/')
    assert response.status_code in (302, 401)
    login(client, 'admin@example.test', 'admin-pass-123')
    dashboard = client.get('/admin/')
    assert dashboard.status_code == 200
    assert b'Orders by month' in dashboard.data


def test_cart_and_checkout_create_pending_order(client, app, customer):
    with app.app_context():
        product_id = Product.query.filter_by(is_available=True).first().id
    client.post(f'/cart/add/{product_id}', data={'quantity': '2'}, follow_redirects=True)
    login(client, 'customer@example.test', 'customer-pass-123')
    checkout = client.post('/checkout', data={
        'delivery_method': 'pickup', 'requested_date': '', 'phone': '08012345678', 'customer_note': 'Demo test order',
        'payment_method': 'manual_confirmation'
    }, follow_redirects=True)
    assert checkout.status_code == 200
    with app.app_context():
        order = Order.query.filter_by(user_id=customer).first()
        transaction = Transaction.query.filter_by(user_id=customer).first()
        assert order is not None
        assert transaction is not None
        assert transaction.status == 'pending'
        assert order.payment_status == 'pending'


def test_custom_order_request_is_saved(client, app):
    response = client.post('/custom-order', data={
        'customer_name': 'Guest Customer', 'email': 'guest@example.test', 'phone': '08000000000',
        'category': 'Cakes', 'description': 'A two-layer chocolate birthday cake with a personal message.',
        'preferred_design': 'Gold and cream', 'requested_date': '', 'budget': '25000'
    }, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        assert CustomOrderApplication.query.count() == 1
        assert CustomOrderApplication.query.first().status == 'pending'


def test_customer_transaction_route_is_private(client, app, customer):
    with app.app_context():
        another = __import__('app.models', fromlist=['User']).User(full_name='Other Customer', email='other@example.test', role='customer')
        another.set_password('other-pass-123')
        db.session.add(another)
        db.session.flush()
        row = Transaction(user_id=another.id, amount=1000, payment_method='manual_confirmation', status='pending')
        db.session.add(row)
        db.session.commit()
        transaction_id = row.id
    login(client, 'customer@example.test', 'customer-pass-123')
    response = client.get(f'/transactions/{transaction_id}')
    assert response.status_code == 404


def test_admin_login_page_is_separate_and_scoped(client, admin):
    admin_login_page = client.get('/admin/login')
    customer_login_page = client.get('/login')
    assert admin_login_page.status_code == 200
    assert b'admin-login-page' in admin_login_page.data
    assert b'Welcome to the studio.' in admin_login_page.data
    assert customer_login_page.status_code == 200
    assert b'New around here?' in customer_login_page.data
    assert b'site-footer-admin-login' not in customer_login_page.data


def test_admin_login_accepts_admin_account_only(client, admin, customer):
    denied = client.post('/admin/login', data={
        'email': 'customer@example.test', 'password': 'customer-pass-123'
    })
    assert denied.status_code == 200
    assert b'Administrator email or password is incorrect.' in denied.data

    accepted = client.post('/admin/login', data={
        'email': 'admin@example.test', 'password': 'admin-pass-123'
    })
    assert accepted.status_code == 302
    assert accepted.headers['Location'].endswith('/admin/')
