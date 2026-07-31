# ChessHub

A Django web app for booking chess tables at a venue. Users can register, browse available time slots, pay online via Razorpay, and manage their bookings. Admins get a dashboard and booking-management views.

## Features

- User registration/login and profile pictures
- Slot booking with plan tiers (Basic, Premium, Custom) across multiple tables and time slots
- Razorpay checkout integration, with signature-verified payment confirmation via:
  - client-side verification call
  - callback redirect (handles bank-redirect flows that never return to the page's JS)
  - server-to-server webhook (source of truth if the browser never makes it back)
- Booking management (view, detail, cancel) and an admin dashboard

## Tech Stack

- Python / Django 6
- SQLite (default dev database)
- Razorpay Python SDK for payments
- Vanilla JS/CSS for the frontend

## Getting Started

### Prerequisites

- Python 3.12+
- A Razorpay account (test keys are fine for local development)

### Setup

```bash
git clone <repo-url>
cd Django

python -m venv env
env\Scripts\activate   # Windows
# source env/bin/activate  # macOS/Linux

pip install -r requirements.txt
```

### Environment variables

Copy `.env.example` to `.env` and fill in the values:

```
SECRET_KEY=your-django-secret-key
DEBUG=True
GOOGLE_API_KEY=
RAZORPAY_KEY_ID=
RAZORPAY_KEY_SECRET=
RAZORPAY_WEBHOOK_SECRET=
```

### Run migrations and start the server

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The app will be available at `http://127.0.0.1:8000/`.

## Project Structure

```
frontend/            Project settings, root URLconf
users/                Auth, registration, profiles
booking/              Slot booking, booking model & services
booking_management/   Booking list/detail/cancel views
payment/              Razorpay order creation, verification, webhook, callback
dashboard/            Admin/user dashboard
templates/            Django templates
static/               CSS/JS/images
```

## Payment Flow Notes

The charged amount is always recalculated server-side from `BookingService.check_booking` rather than trusting the client, and a booking is only persisted once payment is confirmed through one of the three independent confirmation paths above — this guards against lost bookings when a redirect back to the app fails.

## License

No license specified yet.
