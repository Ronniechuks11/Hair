# Database migrations

The local demonstration currently initializes its schema with `db.create_all()` when the Flask application starts. Flask-Migrate is installed and initialized so a migration history can be generated when the project schema is stabilised:

```bash
flask --app run db init
flask --app run db migrate -m "Initial schema"
flask --app run db upgrade
```

Do not run `db init` if a `migrations/` directory already exists. For a production deployment, generate and commit the actual migration scripts, review them, and use `flask db upgrade` as part of deployment rather than relying on `create_all()`.
