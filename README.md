# LostNfound

A Django-powered lost-and-found application with item and claim reports, account
profiles, user reports, attribute search, TF-IDF description similarity, and an
admin interface.

## Local development

Use Python 3.12:

```shell
python -m venv .venv
# Activate the virtual environment, then:
pip install -r requirements.txt
python manage.py migrate
python manage.py check
python manage.py test
python manage.py runserver 127.0.0.1:8000
```

Open <http://127.0.0.1:8000/lostNfound/>. The SQLite database is stored at
`db.sqlite3`; do not delete or reset it to deploy or run tests. Django tests use
a separate temporary test database.

## Production configuration

Set these environment variables in the hosting platform's private environment
configuration (never in source control):

| Variable | Required | Example |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | Yes | A newly generated, private Django secret |
| `DJANGO_DEBUG` | Yes | `false` |
| `DJANGO_ALLOWED_HOSTS` | Yes | `youraccount.pythonanywhere.com` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Yes for HTTPS forms | `https://youraccount.pythonanywhere.com` |
| `DJANGO_STATIC_ROOT` | Recommended | An absolute persistent/static collection path |
| `DJANGO_MEDIA_ROOT` | Recommended | An absolute persistent media path |
| `DJANGO_SECURE_HSTS_SECONDS` | Optional | `3600` after confirming HTTPS is enforced |

Production settings reject a missing secret key, enable HTTPS redirects and
secure session/CSRF cookies, and allow the host and CSRF origins to be set
without editing source files. Keep SQLite and uploaded media on persistent
storage and run only one application instance when using SQLite.

### PythonAnywhere deployment outline

1. Create a Python 3.12 web app and use a persistent project directory. Keep
   the existing database and media files; do not replace them with a fresh
   database when deploying.
2. Install the requirements in that app's virtual environment and configure
   the environment variables above in private hosting configuration. Set the
   allowed host and trusted origin to the actual HTTPS domain.
3. Configure the WSGI entry point to use `mysite.wsgi.application` from the
   project directory.
4. Run `python manage.py check --deploy` and `python manage.py collectstatic`
   from the project directory.
5. Map `/static/` to `DJANGO_STATIC_ROOT` and `/media/` to `DJANGO_MEDIA_ROOT`
   in the hosting platform, then reload the web app and verify the homepage,
   forms, images, and static assets.

Actual deployment requires access to the hosting account and a verified
persistent storage location. Never commit the production secret, database, or
user-uploaded media.
