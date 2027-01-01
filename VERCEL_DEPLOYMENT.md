# Deploying Hairah Cake & More to Vercel

## What was fixed

- The original app always targeted `instance/hairah_demo.db`. That file is ignored by Git, while Vercel's deployed function filesystem is read-only. Startup calls `db.create_all()`, so the app could fail before serving `/`.
- The app now uses `DATABASE_URL` when configured. `postgres://` and `postgresql://` URLs are normalized for the psycopg 3 driver.
- For a quick visual preview only, Vercel falls back to `/tmp/hairah_demo.db`. `/tmp` is writable, but ephemeral and local to a function instance.
- Uploads use `/tmp/hairah-uploads` on Vercel and have a separate `/media/...` route. These uploads are also temporary; configure persistent object storage before accepting customer uploads.
- Python is pinned to 3.12 for a predictable Vercel build.

## Vercel project settings

1. Push the contents of this folder to the connected GitHub repository, or import the repository into Vercel.
2. Set **Root Directory** to the repository root (the folder containing `pyproject.toml`, `requirements.txt`, `run.py`, and `app/`).
3. Leave the build command, output directory, and install command blank/default. Vercel detects Flask from `requirements.txt` and loads `run:app` from `pyproject.toml`.
4. In Project → Settings → Environment Variables, enable **Access to System Environment Variables** so the app can detect the Vercel runtime and use `/tmp` instead of the read-only project directory.
5. Add these environment variables in Vercel → Project → Settings → Environment Variables:

   - `SECRET_KEY` — generate a long random value; do not use the development fallback.
   - `BUSINESS_NAME` — confirmed business name.
   - `BUSINESS_EMAIL`, `BUSINESS_PHONE`, `WHATSAPP_NUMBER`, `BUSINESS_ADDRESS` — verified business contact details.
   - `DATABASE_URL` — a PostgreSQL connection string from a managed database provider (recommended for any real customer/order data).

6. Redeploy after adding the variables.

Generate a secret locally with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

## Important data warning

The `/tmp` SQLite fallback is only to let the storefront render during a deployment preview. Vercel can start more than one function instance and can discard an instance; each instance has its own temporary database. Customer accounts, carts, orders, custom-order requests, contact messages, newsletter signups, settings and admin changes are **not reliably persistent** with this fallback. Do not use it as a live shop database.

For a real deployment, connect a managed PostgreSQL database through `DATABASE_URL`. The app creates missing tables on startup, but `db.create_all()` does not migrate existing tables when model definitions change. Use reviewed schema migrations for later updates.

Uploaded product images and customer reference images also need persistent object storage (for example S3-compatible storage or a provider integration). The Vercel `/tmp` upload fallback is temporary and instance-local.

## Local development

The existing local workflow is unchanged. With no `DATABASE_URL` and no Vercel environment, the app continues to use `instance/hairah_demo.db` and `app/static/uploads/`.
