# PrintQ: Print Queue for a Campus Xerox Shop

Students upload a PDF, see the price instantly, pay by UPI and get a **token number**.
The shopkeeper sees a live queue, opens each file, and moves it along:
**Waiting for payment → In queue → Printing → Ready → Collected.**
Files are **deleted automatically** after pickup, for privacy.

Built with **Python, Flask, SQLAlchemy (SQLite / MySQL), HTML, CSS**.

## Features
- PDF upload with server-side page counting (rejects fake or password-protected PDFs)
- Price menu beside the order form and a full `/prices` page, built from the same settings as the calculator
- Automatic pricing: B/W or colour, single or double-sided, copies, binding
- UPI payment: a one-tap `upi://` link on phones and a QR code on laptops
- Daily token numbers that restart from 1 each day
- **Live order tracker**: a progress bar and queue position ("2 orders ahead of you") that
  update every 5 seconds without reloading (JavaScript polling a small JSON API)
- **Ready alert**: sound, vibration, tab title change and a browser notification when the
  shop marks the order ready
- **Pickup board** (`/board`): a big "Ready for pickup" screen for a TV or spare laptop at the
  counter. It shows token numbers only, no names
- Password-protected shop dashboard with today's orders, pages and earnings
- Uploaded files stored under random names and deleted after collection

## Run it on your laptop (Windows)

```bash
git clone https://github.com/rohitn9892-hue/printq.git
cd printq
python -m venv venv
venv\Scripts\activate          # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:5000** for the student page.
Open **http://127.0.0.1:5000/shop** for the dashboard (default password: `shop123`).
Open **http://127.0.0.1:5000/board** on the counter screen.

**Test it on your phone:** connect your phone to the same Wi-Fi, find your laptop's IP
with `ipconfig` (e.g. 192.168.1.5), and open `http://192.168.1.5:5000` on the phone.

## Settings
Edit `config.py` to change the shop name, UPI ID, dashboard password, prices and the
"At the counter" services shown on the price menu.
**Change the password and the secret key before real use.**

## Switch to MySQL
1. In MySQL: `CREATE DATABASE printq;`
2. `pip install PyMySQL`
3. Set the database URL before running (Windows cmd):
   `set DATABASE_URL=mysql+pymysql://root:YOURPASSWORD@localhost/printq`
4. `python app.py`. The tables are created automatically.

## Project structure
```
app.py          routes: student pages, tracker API, pickup board, shop dashboard
models.py       Order table and status flow
pricing.py      price calculation
config.py       shop settings and prices
templates/      HTML pages (Jinja2)
static/         CSS + tracker.js (live tracker)
```

## Roadmap
- [ ] Live price preview in the browser before upload (pdf.js)
- [ ] Push notifications even when the page is closed (service worker + Web Push)
- [ ] "Ready for pickup" SMS / WhatsApp message
- [ ] Estimated wait time based on the queue
- [ ] Bulk class orders (one upload, 60 copies)
- [ ] Auto-print agent on the shop PC
- [ ] Deploy online (Render / PythonAnywhere)
