import os, secrets, uuid
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from model import db, init_db

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(16)
app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024
UPLOAD = os.path.join(app.static_folder, "uploads")
os.makedirs(UPLOAD, exist_ok=True)
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@wearworld.com").lower()
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")
if not ADMIN_PASSWORD:
    ADMIN_PASSWORD = secrets.token_urlsafe(9)
    print("Admin login:", ADMIN_EMAIL, ADMIN_PASSWORD)
UPI_ID = os.getenv("UPI_ID", "yourupi@bank")   # tumcha UPI ID taka
init_db()

def q(sql, args=(), one=False):
    con = db()
    try:
        rows = con.execute(sql, args).fetchall()
        con.commit()
    finally:
        con.close()
    return (rows[0] if rows else None) if one else rows

# ---------- sample products with pictures ----------
HEX = {"Black": "#222222", "Blue": "#2458a6", "Maroon": "#7b1522"}
TOP = "M100 60L130 48Q150 70 170 48L200 60L255 105L225 140L205 125V250H95V125L75 140L45 105Z"
LONG = "M100 60L130 48Q150 70 170 48L200 60L245 100L265 225L232 232L205 130V250H95V130L68 232L35 225L55 100Z"
SHAPES = {
    "tshirt": TOP,
    "long": LONG,
    "jeans": "M95 45H205L225 265H172L150 120L128 265H75Z",
    "shorts": "M90 80H210L232 200L165 205L150 140L135 205L68 200Z",
    "dress": "M115 45H135Q150 65 165 45H185L180 115L240 260H60L120 115Z",
    "saree": "M125 40H175L190 110L230 265H70L110 110Z",
}
TYPES = [
    ("T-Shirt", "tshirt", 699, ["Nike", "Puma", "Wear World"], ["Men", "Women", "Kids"]),
    ("Shirt", "long", 999, ["Levi's", "Wear World", "Puma"], ["Men", "Kids"]),
    ("Jeans", "jeans", 1599, ["Levi's", "Wear World", "Levi's"], ["Men", "Women", "Kids"]),
    ("Jacket", "long", 2299, ["Nike", "Puma", "Levi's"], ["Men", "Women", "Kids"]),
    ("Hoodie", "long", 1799, ["Nike", "Puma", "Wear World"], ["Men", "Women", "Kids"]),
    ("Shorts", "shorts", 599, ["Nike", "Puma", "Wear World"], ["Men", "Kids"]),
    ("Dress", "dress", 1299, ["Wear World"] * 3, ["Women", "Kids"]),
    ("Kurta", "long", 899, ["Wear World"] * 3, ["Men", "Women", "Kids"]),
    ("Saree", "saree", 1499, ["Wear World"] * 3, ["Women"]),
]
STYLES = [("Classic", "Blue", 0), ("Premium", "Maroon", 400), ("Trendy", "Black", 200)]

def make_image(shape, colour):
    name = f"{shape}_{colour.lower()}.svg"
    with open(os.path.join(UPLOAD, name), "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300">'
                f'<rect width="300" height="300" fill="#f7ead0"/>'
                f'<path d="{SHAPES[shape]}" fill="{HEX[colour]}" stroke="#d4af37" stroke-width="4"/></svg>')
    return name

def seed():
    if q("SELECT COUNT(*) n FROM products", one=True)["n"] >= 10:
        return
    for kind, shape, price, brands, categories in TYPES:
        for category in categories:
            for (style, colour, extra), brand in zip(STYLES, brands):
                name = f"{style} {kind} ({category})"
                if q("SELECT 1 FROM products WHERE name=?", (name,)):
                    continue
                cost = price + extra - (200 if category == "Kids" else 0)
                q("""INSERT INTO products(name,brand,category,price,colour,sizes,image,desc_en,desc_mr)
                     VALUES(?,?,?,?,?,?,?,?,?)""",
                  (name, brand, category, cost, colour, "FREE" if kind == "Saree" else "S,M,L,XL",
                   make_image(shape, colour), f"{style} {kind.lower()} for daily and festive wear.",
                   "रोज आणि सणासुदीला वापरण्यासाठी आरामदायक कपडे."))

seed()

@app.before_request
def csrf():
    session.setdefault("csrf", secrets.token_hex(16))
    if request.method == "POST":
        token = request.form.get("csrf") or request.headers.get("X-CSRF")
        if token != session["csrf"]:
            abort(400)

def admin_only(f):
    @wraps(f)
    def wrap(*a, **k):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return f(*a, **k)
    return wrap

@app.route("/")
def index():
    products = q("SELECT * FROM products ORDER BY sold DESC, RANDOM() LIMIT 24")
    return render_template("index.html", products=products)

@app.route("/shop")
def shop():
    sql, args = "SELECT * FROM products WHERE 1=1", []
    a = request.args
    if a.get("q"):
        sql += " AND (name LIKE ? OR brand LIKE ?)"
        args += [f"%{a['q']}%"] * 2
    for col in ("category", "colour"):
        if a.get(col):
            sql += f" AND {col}=?"
            args.append(a[col])
    if a.get("size"):
        sql += " AND ','||sizes||',' LIKE ?"
        args.append(f"%,{a['size']},%")
    if a.get("max", type=float):
        sql += " AND price<=?"
        args.append(a.get("max", type=float))
    colours = q("SELECT DISTINCT colour FROM products")
    return render_template("shop.html", products=q(sql, args), colours=colours)

@app.route("/product/<int:pid>", methods=["GET", "POST"])
def product(pid):
    p = q("SELECT * FROM products WHERE id=?", (pid,), one=True) or abort(404)
    if request.method == "POST":
        size = request.form.get("size")
        if size not in p["sizes"].split(","):
            abort(400)
        cart = session.get("cart", {})
        key = f"{pid}:{size}"
        cart[key] = min(cart.get(key, 0) + 1, 10)
        session["cart"] = cart
        if request.form.get("action") == "buy":
            return redirect(url_for("cart"))
        flash("Cart madhe add zala!")
    return render_template("product.html", p=p)

def cart_items():
    items = []
    for key, qty in session.get("cart", {}).items():
        pid, size = key.split(":", 1)
        p = q("SELECT * FROM products WHERE id=?", (pid,), one=True)
        if p:
            items.append({"key": key, "p": p, "size": size, "qty": qty, "sub": p["price"] * qty})
    return items

@app.route("/cart", methods=["GET", "POST"])
def cart():
    if request.method == "POST":
        c = session.get("cart", {})
        key = request.form["key"]
        qty = request.form.get("qty", 0, type=int)
        if key in c:
            if qty > 0:
                c[key] = min(qty, 10)
            else:
                c.pop(key)
        session["cart"] = c
        return redirect(url_for("cart"))
    items = cart_items()
    return render_template("cart.html", items=items, total=sum(i["sub"] for i in items), upi=UPI_ID)

@app.post("/checkout")
def checkout():
    if not session.get("uid"):
        flash("Order sathi login kara (customer account).")
        return redirect(url_for("login"))
    items, f = cart_items(), request.form
    if not items:
        return redirect(url_for("shop"))
    pay = f.get("payment")
    if pay not in ("COD", "UPI") or (pay == "UPI" and not f.get("upi_ref")):
        flash("Payment details purna bhara.")
        return redirect(url_for("cart"))
    text = ", ".join(f"{i['p']['name']} ({i['size']}) x{i['qty']}" for i in items)
    q("""INSERT INTO orders(user_id,name,phone,address,items,total,payment,upi_ref,status)
         VALUES(?,?,?,?,?,?,?,?,?)""",
      (session["uid"], f["name"], f["phone"], f"{f['address']}, {f['city']} - {f['pincode']}",
       text, sum(i["sub"] for i in items), pay, f.get("upi_ref", ""),
       "Payment verification pending" if pay == "UPI" else "Placed"))
    for i in items:
        q("UPDATE products SET sold=sold+? WHERE id=?", (i["qty"], i["p"]["id"]))
    session.pop("cart")
    flash("Order successful! Dhanyavad.")
    return redirect(url_for("index"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        f = request.form
        email, pw = f["email"].strip().lower(), f["password"]
        if f.get("action") == "signup":
            if len(pw) < 8 or email == ADMIN_EMAIL or q("SELECT 1 FROM users WHERE email=?", (email,)):
                flash("Email already aahe kiwa password 8 akshar peksha lahan aahe.")
                return redirect(url_for("login"))
            q("INSERT INTO users(name,email,password) VALUES(?,?,?)",
              (f.get("name") or email.split("@")[0], email, generate_password_hash(pw)))
        if email == ADMIN_EMAIL and secrets.compare_digest(pw.encode(), ADMIN_PASSWORD.encode()):
            session["admin"] = True
            return redirect(url_for("dashboard"))
        u = q("SELECT * FROM users WHERE email=?", (email,), one=True)
        if u and check_password_hash(u["password"], pw):
            session["uid"], session["uname"] = u["id"], u["name"]
            return redirect(url_for("index"))
        flash("Chukicha email/password.")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/admin", methods=["GET", "POST"])
@admin_only
def admin():
    if request.method == "POST":
        f = request.form
        pid = f.get("id")
        image = f.get("old_image", "")
        photo = request.files.get("photo")
        if photo and photo.filename:
            ext = photo.filename.rsplit(".", 1)[-1].lower()
            if ext not in ("jpg", "jpeg", "png", "webp"):
                abort(400)
            image = f"{uuid.uuid4().hex}.{ext}"
            photo.save(os.path.join(UPLOAD, image))
        data = [f["name"], f["brand"], f["category"], f.get("price", 0, type=float), f["colour"],
                f["sizes"].replace(" ", "").upper(), image, f["desc_en"], f["desc_mr"]]
        if pid:
            q("""UPDATE products SET name=?,brand=?,category=?,price=?,colour=?,sizes=?,
                 image=?,desc_en=?,desc_mr=? WHERE id=?""", data + [pid])
        else:
            q("""INSERT INTO products(name,brand,category,price,colour,sizes,image,desc_en,desc_mr)
                 VALUES(?,?,?,?,?,?,?,?,?)""", data)
        return redirect(url_for("admin"))
    edit = q("SELECT * FROM products WHERE id=?", (request.args.get("edit"),), one=True)
    return render_template("admin.html", products=q("SELECT * FROM products"), e=edit)

@app.post("/admin/delete/<int:pid>")
@admin_only
def delete(pid):
    q("DELETE FROM products WHERE id=?", (pid,))
    return redirect(url_for("admin"))

@app.route("/dashboard")
@admin_only
def dashboard():
    stats = {
        "Customers": q("SELECT COUNT(*) n FROM users", one=True)["n"],
        "Products": q("SELECT COUNT(*) n FROM products", one=True)["n"],
        "Orders": q("SELECT COUNT(*) n FROM orders", one=True)["n"],
        "Order value (₹)": q("SELECT COALESCE(SUM(total),0) n FROM orders", one=True)["n"],
    }
    return render_template("dashboard.html", stats=stats,
                           orders=q("SELECT * FROM orders ORDER BY id DESC"))

@app.route("/chatbot", methods=["GET", "POST"])
def chatbot():
    if request.method == "POST":
        msg = request.get_json().get("msg", "").lower()
        answers = {"deliver": "Delivery 3-7 divsat hote.", "return": "7 divsat return karu shakta.",
                   "pay": "COD ani UPI available aahe.", "size": "S, M, L, XL sizes aahet.",
                   "price": "Shop page var price filter vapra."}
        reply = next((v for k, v in answers.items() if k in msg),
                     "Delivery, return, payment, size kiwa price baddal vichara.")
        return jsonify(reply=reply)
    return render_template("chatbot.html")

if __name__ == "__main__":
    app.run()