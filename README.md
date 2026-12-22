# PC parts inventory

Django boilerplate for a PC parts shop. Staff can catalog parts, track bin locations, and record receive / issue / adjust movements. SQLite is the default database. Dashboard totals and low-stock lists are loaded with raw SQL.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_inventory
python manage.py runserver
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/).

Local login created by the seed command:

- Username: `staff`
- Password: `inventory`

Django admin is at [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/) with the same account.

## What is included

- `inventory` app: categories, brands, suppliers, parts, stock ledger
- Shop-floor pages for overview, catalog, stock moves, and the ledger
- `sql/schema.sql` — SQL equivalent of the Django models
- `sql/queries.sql` — report queries you can run against the database
- `inventory/queries.py` — the same reports executed from Django with bound parameters

## PostgreSQL

```bash
pip install "psycopg[binary]>=3.2"
export POSTGRES_DB=pcshop
export POSTGRES_USER=postgres
export POSTGRES_PASSWORD=secret
export POSTGRES_HOST=127.0.0.1
python manage.py migrate
```

Leave `POSTGRES_DB` unset to keep using SQLite (`db.sqlite3`).

## Useful commands

```bash
python manage.py seed_inventory --reset
python manage.py test
python manage.py createsuperuser
```
