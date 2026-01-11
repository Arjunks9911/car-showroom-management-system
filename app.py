from flask import Flask, render_template, request, redirect, session
import pymysql

app = Flask(__name__)
app.secret_key = "carshowroomsecret"

# Database connection
db = pymysql.connect(
    host="localhost",
    user="flaskuser",
    password="flask123",
    database="car_showroom",
    cursorclass=pymysql.cursors.DictCursor
)

# ---------------- LOGIN ----------------
@app.route("/")
def login():
    return render_template("login.html")

@app.route("/login", methods=["POST"])
def do_login():
    cur = db.cursor()
    cur.execute(
        "SELECT * FROM users WHERE username=%s AND password=%s",
        (request.form["username"], request.form["password"])
    )
    user = cur.fetchone()

    if user:
        session["user"] = user["username"]
        session["role"] = user["role"]
        session.pop("admin_verified", None)
        return redirect("/dashboard")

    return "Invalid login"

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------------- DASHBOARD (BUYERS) ----------------
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")

    brand = request.args.get("brand")
    min_price = request.args.get("min_price")
    max_price = request.args.get("max_price")

    query = """
        SELECT cars.*, manufacturers.name AS brand
        FROM cars
        JOIN manufacturers ON cars.manufacturer_id = manufacturers.manufacturer_id
        WHERE 1=1
    """
    params = []

    if brand:
        query += " AND manufacturers.name=%s"
        params.append(brand)
    if min_price:
        query += " AND cars.price >= %s"
        params.append(min_price)
    if max_price:
        query += " AND cars.price <= %s"
        params.append(max_price)

    cur = db.cursor()
    cur.execute("SELECT name FROM manufacturers")
    brands = cur.fetchall()

    cur.execute(query, params)
    cars = cur.fetchall()

    return render_template("dashboard.html", cars=cars, brands=brands)

# ---------------- ADMIN PASSWORD GATE ----------------
@app.route("/admin", methods=["GET", "POST"])
def admin_gate():
    if session.get("role") != "admin":
        return redirect("/dashboard")

    if request.method == "POST":
        if request.form["admin_pass"] == "admin@123":
            session["admin_verified"] = True
            return redirect("/admin/panel")
        else:
            return render_template("admin_login.html", error="Wrong admin password")

    return render_template("admin_login.html")

# ---------------- ADMIN PANEL ----------------
@app.route("/admin/panel")
def admin_panel():
    if not session.get("admin_verified"):
        return redirect("/admin")

    cur = db.cursor()
    cur.execute("""
        SELECT cars.car_id, manufacturers.name AS brand, cars.model_name
        FROM cars
        JOIN manufacturers ON cars.manufacturer_id = manufacturers.manufacturer_id
    """)
    cars = cur.fetchall()

    return render_template("admin.html", cars=cars)

# ---------------- ADMIN ADD ----------------
@app.route("/admin/add", methods=["POST"])
def admin_add():
    if not session.get("admin_verified"):
        return redirect("/admin")

    cur = db.cursor()
    cur.execute("""
        INSERT INTO cars
        (manufacturer_id, model_name, price, fuel_type, transmission,
         mileage, engine, seating, description)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, (
        request.form["manufacturer_id"],
        request.form["model_name"],
        request.form["price"],
        request.form["fuel_type"],
        request.form["transmission"],
        request.form["mileage"],
        request.form["engine"],
        request.form["seating"],
        request.form["description"]
    ))
    db.commit()

    return redirect("/admin/panel")

# ---------------- ADMIN UPDATE ----------------
@app.route("/admin/update/<int:cid>", methods=["POST"])
def admin_update(cid):
    if not session.get("admin_verified"):
        return redirect("/admin")

    cur = db.cursor()
    cur.execute("""
        UPDATE cars SET
            price=%s,
            fuel_type=%s,
            transmission=%s,
            mileage=%s,
            engine=%s,
            seating=%s,
            description=%s
        WHERE car_id=%s
    """, (
        request.form["price"],
        request.form["fuel_type"],
        request.form["transmission"],
        request.form["mileage"],
        request.form["engine"],
        request.form["seating"],
        request.form["description"],
        cid
    ))
    db.commit()

    return redirect("/admin/panel")

# ---------------- ADMIN DELETE ----------------
@app.route("/admin/delete/<int:cid>")
def admin_delete(cid):
    if not session.get("admin_verified"):
        return redirect("/admin")

    cur = db.cursor()
    cur.execute("DELETE FROM cars WHERE car_id=%s", (cid,))
    db.commit()

    return redirect("/admin/panel")

# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)
