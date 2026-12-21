"""
PrintQ - a print queue for a campus xerox shop.

Students:  upload a PDF -> see the price -> pay by UPI -> get a token -> track status
Shopkeeper: log in -> see the live queue -> open the file -> move the order along

Run it with:  python app.py   then open http://127.0.0.1:5000
"""
import os
import uuid
from datetime import date
from functools import wraps
from urllib.parse import urlencode

import qrcode
import qrcode.image.svg
from flask import (Flask, abort, flash, jsonify, redirect, render_template,
                   request, send_from_directory, session, url_for)
from pypdf import PdfReader
from pypdf.errors import PdfReadError

import config
from models import COLLECTED, IN_QUEUE, PRINTING, READY, Order, db
from pricing import calculate_price

app = Flask(__name__)
app.config.from_object(config)
db.init_app(app)

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
with app.app_context():
    db.create_all()  # creates the tables the first time you run the app


# ---------------------------------------------------------------- helpers

def count_pdf_pages(path):
    """Return the number of pages, or None if the file isn't a readable PDF."""
    try:
        reader = PdfReader(path)
        if reader.is_encrypted:
            return None  # password-protected PDFs can't be printed by the shop
        return len(reader.pages)
    except (PdfReadError, OSError, ValueError):
        return None


def upi_link(order):
    """A upi:// link. On a phone, tapping it opens GPay / PhonePe / Paytm with
    the amount already filled in."""
    params = {
        "pa": config.SHOP_UPI_ID,
        "pn": config.SHOP_NAME,
        "am": f"{order.price:.2f}",
        "cu": "INR",
        "tn": f"PrintQ token {order.token}",
    }
    return "upi://pay?" + urlencode(params)


def qr_svg(data):
    """Make a QR code as an SVG string (so laptop users can scan it with their phone)."""
    img = qrcode.make(data, image_factory=qrcode.image.svg.SvgPathImage, box_size=8)
    return img.to_string(encoding="unicode")


def shop_login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("is_shop"):
            return redirect(url_for("shop_login"))
        return view(*args, **kwargs)
    return wrapper


def build_price_menu():
    """Everything the price menu shows, built from config.py so the menu
    always matches what the price calculator actually charges."""
    bw = config.PRICE_PER_PAGE["bw"]
    color = config.PRICE_PER_PAGE["color"]
    d = config.DOUBLE_SIDED_MULTIPLIER
    return {
        "printing": [
            ("Black & white, single-sided", bw),
            ("Black & white, double-sided", bw * d),
            ("Colour, single-sided", color),
            ("Colour, double-sided", color * d),
        ],
        "binding": [(name.capitalize(), cost)
                    for name, cost in config.BINDING_PRICES.items() if cost],
        "extras": config.EXTRA_SERVICES,
        # a worked example so students can sanity-check the maths
        "example": calculate_price(10, 1, False, False, "staple"),
    }


@app.template_filter("rupees")
def rupees(value):
    """2.0 -> '₹2', 1.6 -> '₹1.60'"""
    return f"₹{value:g}" if float(value).is_integer() else f"₹{value:.2f}"


@app.context_processor
def add_shop_name():
    return {"shop_name": config.SHOP_NAME}


# ---------------------------------------------------------------- student side

@app.route("/", methods=["GET", "POST"])
def new_order():
    if request.method == "GET":
        return render_template("upload.html", prices=config.PRICE_PER_PAGE,
                               binding_prices=config.BINDING_PRICES,
                               menu=build_price_menu())

    # 1. Read and check the form
    name = request.form.get("name", "").strip()
    phone = request.form.get("phone", "").strip()
    file = request.files.get("pdf")
    try:
        copies = int(request.form.get("copies", 1))
    except ValueError:
        copies = 0
    color = request.form.get("color") == "color"
    double_sided = request.form.get("sides") == "double"
    binding = request.form.get("binding", "none")
    notes = request.form.get("notes", "").strip()[:300]

    errors = []
    if not name:
        errors.append("Please enter your name.")
    if not (phone.isdigit() and len(phone) == 10):
        errors.append("Please enter a 10-digit phone number.")
    if not file or not file.filename.lower().endswith(".pdf"):
        errors.append("Please choose a PDF file.")
    if not 1 <= copies <= 100:
        errors.append("Copies must be between 1 and 100.")
    if binding not in config.BINDING_PRICES:
        errors.append("Invalid binding option.")
    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("new_order"))

    # 2. Save the file under a random name (never trust the uploaded filename)
    stored_name = uuid.uuid4().hex + ".pdf"
    path = os.path.join(app.config["UPLOAD_FOLDER"], stored_name)
    file.save(path)

    # 3. Count pages on the server
    pages = count_pdf_pages(path)
    if not pages:
        os.remove(path)
        flash("That file couldn't be read as a PDF (or it is password-protected).", "error")
        return redirect(url_for("new_order"))

    # 4. Create the order
    order = Order(
        token=Order.next_token_for_today(),
        student_name=name,
        phone=phone,
        original_filename=file.filename[:200],
        stored_filename=stored_name,
        pages=pages,
        copies=copies,
        color=color,
        double_sided=double_sided,
        binding=binding,
        notes=notes or None,
        price=calculate_price(pages, copies, color, double_sided, binding),
    )
    db.session.add(order)
    db.session.commit()
    return redirect(url_for("order_status", code=order.code))


@app.route("/prices")
def price_list():
    return render_template("prices.html", menu=build_price_menu())


@app.route("/order/<code>")
def order_status(code):
    order = Order.query.filter_by(code=code).first_or_404()
    link = upi_link(order)
    return render_template("status.html", order=order, upi_link=link,
                           qr=qr_svg(link), upi_id=config.SHOP_UPI_ID)


# ---------------------------------------------------------------- live tracking

@app.route("/api/order/<code>")
def order_api(code):
    """The tracker page calls this every few seconds to check for updates."""
    order = Order.query.filter_by(code=code).first_or_404()
    return jsonify(order.to_tracker_json())


def board_data():
    def tokens(status):
        rows = (Order.query.filter_by(status=status, order_date=date.today())
                .order_by(Order.created_at).all())
        return [o.token for o in rows]
    return {"ready": tokens(READY), "printing": tokens(PRINTING),
            "queue": tokens(IN_QUEUE)}


@app.route("/board")
def board():
    """A big 'Ready for pickup' screen for the shop counter (like at a food court).
    Shows token numbers only, no names, for privacy."""
    return render_template("board.html", data=board_data())


@app.route("/api/board")
def board_api():
    return jsonify(board_data())


# ---------------------------------------------------------------- shopkeeper side

@app.route("/shop/login", methods=["GET", "POST"])
def shop_login():
    if request.method == "POST":
        if request.form.get("password") == config.SHOP_PASSWORD:
            session["is_shop"] = True
            return redirect(url_for("dashboard"))
        flash("Wrong password.", "error")
    return render_template("login.html")


@app.route("/shop/logout")
def shop_logout():
    session.pop("is_shop", None)
    return redirect(url_for("shop_login"))


@app.route("/shop")
@shop_login_required
def dashboard():
    active = (Order.query.filter(Order.status != COLLECTED)
              .order_by(Order.created_at).all())
    today_done = Order.query.filter_by(order_date=date.today(), status=COLLECTED).all()
    stats = {
        "active": len(active),
        "collected_today": len(today_done),
        "earned_today": sum(o.price for o in today_done),
        "pages_today": sum(o.pages * o.copies for o in today_done),
    }
    return render_template("dashboard.html", orders=active, stats=stats)


@app.route("/shop/order/<int:order_id>/advance", methods=["POST"])
@shop_login_required
def advance_order(order_id):
    order = db.get_or_404(Order, order_id)
    if not order.next_action:
        abort(400)
    order.status = order.next_action[0]

    # Privacy: once the student has collected the prints, delete their file.
    if order.status == COLLECTED and order.stored_filename:
        path = os.path.join(app.config["UPLOAD_FOLDER"], order.stored_filename)
        if os.path.exists(path):
            os.remove(path)
        order.stored_filename = None

    db.session.commit()
    return redirect(url_for("dashboard"))


@app.route("/shop/file/<int:order_id>")
@shop_login_required
def open_file(order_id):
    order = db.get_or_404(Order, order_id)
    if not order.stored_filename:
        abort(404)
    return send_from_directory(app.config["UPLOAD_FOLDER"], order.stored_filename,
                               mimetype="application/pdf",
                               download_name=order.original_filename)


@app.errorhandler(413)
def too_large(_):
    flash("File is too large (max 20 MB).", "error")
    return redirect(url_for("new_order"))


if __name__ == "__main__":
    # host="0.0.0.0" lets phones on the same Wi-Fi open the app using your laptop's IP
    app.run(host="0.0.0.0", port=5000, debug=True)
