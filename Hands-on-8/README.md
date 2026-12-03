# NetPulse: Django Fundamentals and Admin

An independent Django application for a network device inventory. It uses Django's ORM, SQLite, server-rendered templates, and built-in Admin; it does not depend on earlier NetPulse applications or databases. This is a local learning project, not a production deployment.

## Setup

Python 3.10 or later is required. From this directory:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8085
```

On Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1` instead. Create your own admin account interactively and keep its password private. Open `http://127.0.0.1:8085/`, `http://127.0.0.1:8085/devices/`, or `http://127.0.0.1:8085/admin/`. Use another port if 8085 is occupied. Development settings and the default local secret key are not suitable for production.

## Database and Admin

The `devices` app defines a Device model; `netpulse_django` supplies the project's settings and routes. Migrations describe and apply schema changes:

```sh
python manage.py makemigrations
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
```

Sign in to Django Admin to add, change, search and filter devices. The dashboard's Add device button opens the Admin creation page.

## Demo data and tests

```sh
python manage.py seed_devices
python manage.py seed_devices
python manage.py check
python manage.py test
```

On a fresh database the first seed creates 15 devices and the second creates 0. Totals are 15 devices, 11 online, 4 offline and 5 locations, with 5 of each type. Existing IDs are preserved, so an existing database can show different totals. Tests use an isolated test database.

## ORM and MTV

Run `python manage.py shell` and try:

```python
from devices.models import Device
Device.objects.all()
Device.objects.count()
Device.objects.filter(status='Online')
Device.objects.filter(device_type='Router')
Device.objects.filter(location='Chennai')
Device.objects.filter(device_name__icontains='router')
```

The ORM translates these queries into SQL (for example, `filter(status='Online')` becomes a `WHERE` condition). A request flows from browser to URL, view, model/ORM, SQLite and template, then back to the browser. The view computes current totals and applies inventory filters without modifying data.

## Evidence checklist

- Admin Devices page with Add and Change actions.
- Dashboard totals of 15 / 11 / 4 / 5 on a fresh database.
- Inventory search and status/type filters, plus the Admin Add device page.
- First and second seed outputs and passing Django tests.

The `evidence/` folder contains dashboard, combined filter, test, and seed screenshots. The seed screenshot uses an isolated fresh Django test database. Admin screenshots require signing in with your own interactively created superuser; credentials and the local database are intentionally not included.