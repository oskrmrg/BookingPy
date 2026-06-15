from flask import Flask, flash, render_template, request, redirect, session
import sqlite3
import os

app = Flask(__name__)

app.secret_key = "bookingpy_secret_key"

# Route to index page
@app.route("/")
def home():
    return render_template("index.html")

# Route to dashboard page
@app.route("/dashboard")
def dashboard():
    
    if "user_id" not in session:
        return redirect("/login")
    
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id,
               service,
               booking_date,
               booking_time,
               status
        FROM bookings
        WHERE user_id = ?
    """, (session["user_id"],))

    bookings = cursor.fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        bookings=bookings
    )

# Route to admin login
@app.route("/admin")
def admin():

    if "user_id" not in session:
        return redirect("/login")

    if session["user_role"] != "admin":
        return "Access Denied"

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            bookings.id,
            users.name,
            bookings.service,
            bookings.booking_date,
            bookings.booking_time,
            bookings.status
        FROM bookings
        JOIN users
        ON bookings.user_id = users.id
    """)

    bookings = cursor.fetchall()

    conn.close()

    return render_template(
        "admin.html",
        bookings=bookings
    )

# Route to register page
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO users
            (name, email, password, rol)
            VALUES (?, ?, ?, ?)
        """, (name, email, password, "customer"))

        conn.commit()
        conn.close()

        return redirect("/")

    return render_template("register.html")

# Route to login page
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute("""
            SELECT *FROM users
            WHERE email = ?
            AND password = ?
        """, (email, password))

        user = cursor.fetchone()

        conn.close()

        if user:
            session["user_id"] = user[0]
            session["user_name"] = user[1]
            session["user_role"] = user[4]

            flash(f"Welcome, {user[1]}!")

            if user[4] == "admin":
                return redirect("/admin")

            return redirect("/dashboard")
        else:
            flash("Invalid email or password.", "danger")
            return redirect("/login")
        
    return render_template("login.html")

# Route to complete booking by Admin
@app.route("/complete/<int:booking_id>")
def complete_booking(booking_id):

    if "user_id" not in session:
        return redirect("/login")

    if session["user_role"] != "admin":
        return "Access Denied"

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE bookings
        SET status = 'Completed'
        WHERE id = ?
    """, (booking_id,))

    conn.commit()
    conn.close()

    return redirect("/admin")

# Route to cancel booking by Admin
@app.route("/admin_cancel/<int:booking_id>")
def admin_cancel_booking(booking_id):

    if "user_id" not in session:
        return redirect("/login")

    if session["user_role"] != "admin":
        return "Access Denied"

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE bookings
        SET status = 'Cancelled'
        WHERE id = ?
    """, (booking_id,))

    conn.commit()
    conn.close()

    return redirect("/admin")

# Route to logout page 
@app.route("/logout")
def logout():

    session.clear()

    return render_template("logout.html")

# Route to booking page
@app.route("/booking", methods=["GET", "POST"])
def booking():
    if "user_id" not in session:
        return redirect("/login")
    
    if request.method == "POST":

        service = request.form["service"]
        date = request.form["date"]
        time = request.form["time"]

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM bookings
            WHERE booking_date = ? AND booking_time = ?
        """, (date, time))
     
        existing_booking = cursor.fetchone()

        if existing_booking:
            conn.close()
            return "Selected time slot is not available."

        cursor.execute("""
            INSERT INTO bookings
            (user_id, service, booking_date, booking_time)
            VALUES (?, ?, ?, ?)
        """,
        (
            session["user_id"],
            service,
            date,
            time
        ))

        conn.commit()
        conn.close()

        return redirect("/dashboard")

    return render_template("booking.html")

# Route to cancel booking
@app.route("/cancel/<int:booking_id>")
def cancel_booking(booking_id):

    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE bookings
        SET status = 'Cancelled'
        WHERE id = ?
    """, (booking_id,))

    conn.commit()
    conn.close()

    return redirect("/dashboard")

# Route to create Admin User
@app.route("/create_admin")
def create_admin():

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO users
        (name, email, password, rol)
        VALUES (?, ?, ?, ?)
    """,
    (
        "Admin",
        "admin@bookingpy.com",
        "admin123",
        "admin"
    ))

    conn.commit()
    conn.close()

    return "Admin created successfully!"

# Route to create booking by Admin
@app.route("/admin_booking", methods=["GET", "POST"])
def admin_booking():

    if "user_id" not in session:
        return redirect("/login")

    if session["user_role"] != "admin":
        return "Access Denied"

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    if request.method == "POST":

        user_id = request.form["user_id"]
        service = request.form["service"]
        date = request.form["date"]
        time = request.form["time"]

        print("Selected customer ID:", user_id)

        cursor.execute("""
            SELECT *
            FROM bookings
            WHERE booking_date = ?
            AND booking_time = ?
        """, (date, time))

        existing_booking = cursor.fetchone()

        if existing_booking:
            conn.close()
            return "Selected time slot is not available."

        print("Creating booking for:",
            user_id,
            service,
            date,
            time
        )
        cursor.execute("""
            INSERT INTO bookings
            (user_id, service, booking_date, booking_time)
            VALUES (?, ?, ?, ?)
        """,
        (user_id, service, date, time))

        conn.commit()

        conn.close()

        return redirect("/admin")

    cursor.execute("""
        SELECT id, name
        FROM users
        WHERE rol = 'customer'
    """)

    users = cursor.fetchall()

    conn.close()

    return render_template(
        "admin_booking.html",
        users=users
    )

# Route to delete booking by Admin
@app.route("/delete/<int:booking_id>")
def delete_booking(booking_id):

    if "user_id" not in session:
        return redirect("/login")

    if session["user_role"] != "admin":
        return "Access Denied"

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM bookings
        WHERE id = ?
    """, (booking_id,))

    conn.commit()
    conn.close()

    return redirect("/admin")

##################

@app.route("/bookings_structure")
def bookings_structure():

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("PRAGMA table_info(bookings)")

    columns = cursor.fetchall()

    conn.close()

    return str(columns)

##################

if __name__ == "__main__":
    app.run(debug=True)