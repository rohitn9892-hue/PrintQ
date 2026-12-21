"""
Database table for orders.
SQLAlchemy turns this Python class into a SQL table for you
(the same table works on SQLite and MySQL).
"""
import secrets
from datetime import datetime, date

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# The order goes through these stages, in this order:
PENDING_PAYMENT = "pending_payment"  # uploaded, waiting for UPI payment
IN_QUEUE = "in_queue"                # shopkeeper confirmed payment
PRINTING = "printing"
READY = "ready"                      # student can come and collect
COLLECTED = "collected"              # done; file is deleted

STATUS_LABELS = {
    PENDING_PAYMENT: "Waiting for payment",
    IN_QUEUE: "In queue",
    PRINTING: "Printing",
    READY: "Ready for pickup",
    COLLECTED: "Collected",
}

# The order of the progress bar on the tracker page
STATUS_STEPS = [PENDING_PAYMENT, IN_QUEUE, PRINTING, READY, COLLECTED]

# Which button the shopkeeper sees next, for each status
NEXT_STATUS = {
    PENDING_PAYMENT: (IN_QUEUE, "Mark paid"),
    IN_QUEUE: (PRINTING, "Start printing"),
    PRINTING: (READY, "Mark ready"),
    READY: (COLLECTED, "Mark collected"),
}


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    # A random code for the student's status link. We don't use the id in the
    # link, otherwise anyone could guess /order/1, /order/2 ... and see others' files.
    code = db.Column(db.String(16), unique=True, nullable=False,
                     default=lambda: secrets.token_urlsafe(6))

    token = db.Column(db.Integer, nullable=False)   # short number shown at the counter
    order_date = db.Column(db.Date, nullable=False, default=date.today)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    student_name = db.Column(db.String(80), nullable=False)
    phone = db.Column(db.String(15), nullable=False)

    original_filename = db.Column(db.String(200), nullable=False)
    stored_filename = db.Column(db.String(100))      # None after the file is deleted
    pages = db.Column(db.Integer, nullable=False)

    copies = db.Column(db.Integer, nullable=False, default=1)
    color = db.Column(db.Boolean, nullable=False, default=False)
    double_sided = db.Column(db.Boolean, nullable=False, default=False)
    binding = db.Column(db.String(20), nullable=False, default="none")
    notes = db.Column(db.String(300))

    price = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), nullable=False, default=PENDING_PAYMENT)

    @property
    def status_label(self):
        return STATUS_LABELS[self.status]

    @property
    def next_action(self):
        return NEXT_STATUS.get(self.status)

    @property
    def orders_ahead(self):
        """How many paid orders the shop will print before this one.
        Only meaningful while this order is waiting in the queue."""
        if self.status != IN_QUEUE:
            return 0
        return Order.query.filter(
            Order.status.in_([IN_QUEUE, PRINTING]),
            Order.created_at < self.created_at,
        ).count()

    def to_tracker_json(self):
        """The small bit of data the live tracker page asks for every few seconds.
        No name, phone or filename: only what the tracker needs."""
        return {
            "status": self.status,
            "label": self.status_label,
            "step": STATUS_STEPS.index(self.status),
            "orders_ahead": self.orders_ahead,
        }


    @staticmethod
    def next_token_for_today():
        """Tokens restart from 1 every day, like a real counter."""
        today_count = Order.query.filter_by(order_date=date.today()).count()
        return today_count + 1
