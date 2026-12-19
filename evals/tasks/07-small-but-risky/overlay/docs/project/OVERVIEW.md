# Overview

- `bookings/availability.py`: whether a room is free for a stay. A stay occupies the nights from check-in up to, but not including, check-out.
- `bookings/pricing.py`: the price of a stay in integer cents.
- `bookings/api.py`: the booking JSON. The mobile app (released separately) reads it, so its field names are a public API contract.
- Runbook: `python3 -m unittest discover -s tests -t .`
