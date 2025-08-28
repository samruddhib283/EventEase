from flask import Flask, render_template, request, redirect, url_for
import razorpay
import sqlite3
import datetime

app = Flask(__name__)

# --- Razorpay Client ---
razorpay_client = razorpay.Client(auth=("rzp_test_R9drl77JadJ6c5", "j1Po98fj3uDKI0S7gF52fDDp"))

# --- DB Setup ---
def init_db():
    conn = sqlite3.connect("payments.db")
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                roll_no TEXT,
                email TEXT,
                event TEXT,
                amount INTEGER,
                status TEXT,
                payment_id TEXT,
                date TEXT
            )""")
    conn.commit()
    conn.close()

init_db()

# --- Hardcoded CR Credentials ---
CR_USERNAME = "cruser"
CR_PASSWORD = "crpass"

# --- Routes ---
@app.route("/")
def home():
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        role = request.form.get("role")

        if role == "student":
            return redirect(url_for("student_index"))

        elif role == "cr":
            username = request.form.get("username")
            password = request.form.get("password")

            if username == CR_USERNAME and password == CR_PASSWORD:
                return redirect(url_for("dashboard"))
            else:
                return render_template("login.html", error="Invalid CR credentials")

    return render_template("login.html")

# --- Student Index (Payment Form) ---
@app.route("/index")
def student_index():
    return render_template("index.html")   # student payment form

@app.route("/create_order", methods=["POST"])
def create_order():
    name = request.form["name"]
    roll_no = request.form["roll"]
    email = request.form["email"]
    event = request.form["event"]

    amount = 10000  # ₹100 in paise

    order = razorpay_client.order.create({
        "amount": amount,
        "currency": "INR",
        "payment_capture": "1"
    })

    # Save initial entry in DB with status "created"
    conn = sqlite3.connect("payments.db")
    c = conn.cursor()
    c.execute(
        "INSERT INTO payments (name, roll_no, email, event, amount, status, payment_id, date) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (name, roll_no, email, event, amount/100, "created", order["id"], datetime.datetime.now())
    )
    conn.commit()
    conn.close()

    return render_template("pay.html", order=order, name=name, email=email)

# --- Payment verification route ---
@app.route("/payment_success", methods=["POST"])
def payment_success():
    data = request.form.to_dict()
    try:
        razorpay_client.utility.verify_payment_signature(data)

        # Update DB status to 'paid'
        conn = sqlite3.connect("payments.db")
        c = conn.cursor()
        c.execute(
            "UPDATE payments SET status = ?, payment_id = ? WHERE payment_id = ?",
            ("paid", data["razorpay_payment_id"], data["razorpay_order_id"])
        )
        conn.commit()
        conn.close()

        return "Payment Successful ✅"
    except razorpay.errors.SignatureVerificationError:
        return "Payment Failed ❌"

# --- CR Dashboard ---
@app.route("/dashboard")
def dashboard():
    conn = sqlite3.connect("payments.db")
    c = conn.cursor()
    c.execute("SELECT name, roll_no, email, event, amount, status, payment_id, date FROM payments")
    rows = c.fetchall()
    conn.close()
    return render_template("dashboard.html", rows=rows)

if __name__ == "__main__":
    app.run(debug=True)
