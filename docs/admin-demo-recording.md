# Admin demo recording plan

Target length: 3–4 minutes. Record at 1080p with the browser zoom set to 100%. Use demo data only; do not show real passenger details, passwords, or environment variables.

## Before recording

1. Start MySQL and confirm the `bascodetech_db` database is migrated.
2. Start Django with `python manage.py runserver` and sign in with a demo administrator account.
3. Seed or create one active route, one bus, and at least two future schedules.
4. Create one passenger account and one booking so the dashboard and report have data.
5. Close unrelated browser tabs and open the app at `/accounts/login/`.

## Recording sequence

1. **Sign in (15–20 sec):** log in as the administrator and show the operations overview.
2. **Dashboard (35–45 sec):** point out total bookings, upcoming departures, active buses, passenger count, recent bookings, and confirmed revenue.
3. **Transport management (60–75 sec):** open Transport. Show route and bus lists, then schedules. Briefly demonstrate adding or editing a demo record and filtering schedules.
4. **Booking report (30–40 sec):** open Booking report, select a date range, run it, and show the matching booking rows and paid revenue summary.
5. **Access and sign out (15–20 sec):** identify the Django admin shortcut, then log out. Do not expose the password.

## Narration prompts

- “The operations overview gives administrators a quick view of reservations, active vehicles, and upcoming departures.”
- “Transport management covers routes, buses, and schedules, with filters for finding records.”
- “The booking report can be narrowed to a date range and summarizes paid revenue from the matching bookings.”

Before presenting the recording, verify the displayed totals against the demo database and remove any real personal information from the dataset.
