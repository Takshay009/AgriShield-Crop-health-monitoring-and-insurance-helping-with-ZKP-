"""Seed insurance_admin / rsk_expert users (register creates farmer only).

Usage (from backend/):
    JWT_SECRET=... python scripts/seed_roles.py --email admin@example.com --role insurance_admin [--name Admin --password secret123]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import SessionLocal
import models
import auth

ALLOWED_ROLES = {"farmer", "insurance_admin", "rsk_expert"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--email", required=True)
    ap.add_argument("--role", required=True, choices=sorted(ALLOWED_ROLES))
    ap.add_argument("--name", default="Admin")
    ap.add_argument("--password", default="admin12345")
    args = ap.parse_args()

    if len(args.password) < 8:
        raise SystemExit("password must be >= 8 chars")

    db = SessionLocal()
    try:
        user = db.query(models.User).filter(models.User.email == args.email).first()
        if user:
            user.role = args.role
            print(f"Updated {args.email} -> role={args.role}")
        else:
            user = models.User(
                name=args.name,
                email=args.email,
                password_hash=auth.get_password_hash(args.password),
                role=args.role,
            )
            db.add(user)
            print(f"Created {args.email} with role={args.role}")
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    main()
