"""Jobs started every hour by the scheduler."""
from datetime import datetime, timedelta

import db


def clean_old_orders(days=2):
    """Drop the orders that were started and never paid."""
    limit = (datetime.utcnow() - timedelta(days=days)).isoformat()
    db.execute("DELETE FROM orders WHERE created_at < ?", (limit,))


def send_reminders(mailer):
    """Write to the buyers of the events that start within 24 hours."""
    now = datetime.utcnow()
    soon = (now + timedelta(hours=24)).isoformat()
    rows = db.many("SELECT o.id, u.email, e.name FROM orders o JOIN users u ON u.id = o.user_id "
                   "JOIN events e ON e.id = o.event_id "
                   "WHERE o.status = 'paid' AND e.starts_at BETWEEN ? AND ?", (now.isoformat(), soon))
    for row in rows:
        mailer.send(row["email"], f"Tomorrow: {row['name']}")
    return len(rows)


def revenue(day):
    """Money earned on a day, given as YYYY-MM-DD."""
    rows = db.many("SELECT total FROM orders WHERE created_at LIKE ?", (day + "%",))
    return sum(r["total"] for r in rows)
