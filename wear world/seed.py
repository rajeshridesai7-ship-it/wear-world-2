import os
from model import query, init_db

FOLDER = os.path.join("static", "uploads")
os.makedirs(FOLDER, exist_ok=True)
init_db()

HEX = {"Black": "#222222", "Blue": "#2458a6", "Maroon": "#7b1522", "White": "#ffffff"}

TOP = "M100 60 L130 48 Q150 70 170 48 L200 60 L255 105 L225 140 L205 125 L205 250 L95 250 L95 125 L75 140 L45 105 Z"
LONG = "M100 60 L130 48 Q150 70 170 48 L200 60 L245 100 L265 225 L232 232 L205 130 L205 250 L95 250 L95 130 L68 232 L35 225 L55 100 Z"
SHAPES = {
    "tshirt": TOP,
    "long": LONG,
    "jeans": "M95 45 L205 45 L225 265 L172 265 L150 120 L128 265 L75 265 Z",
    "shorts": "M90 80 L210 80 L232 200 L165 205 L150 140 L135 205 L68 200 Z",
    "dress": "M115 45 L135 45 Q150 65 165 45 L185 45 L180 115 L240 260 L60 260 L120 115 Z",
    "saree": "M125 40 L175 40 L190 110 L230 265 L70 265 L110 110 Z",
}
DETAIL = {
    "long": "M150 62 L150 250",
    "jeans": "M95 68 L205 68 M150 68 L150 120",
    "shorts": "M90 100 L210 100",
    "dress": "M120 115 L180 115",
    "saree": "M178 55 Q120 130 90 262 M76 245 L224 245",
}

def make_image(filename, shape, colour):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300">
<rect width="300" height="300" fill="#f7ead0"/>
<ellipse cx="150" cy="274" rx="95" ry="9" fill="#00000022"/>
<path d="{SHAPES[shape]}" fill="{HEX[colour]}" stroke="#b8952e" stroke-width="4" stroke-linejoin="round"/>
<path d="{DETAIL.get(shape, '')}" fill="none" stroke="#d4af37" stroke-width="4"/>
</svg>'''
    with open(os.path.join(FOLDER, filename), "w") as f:
        f.write(svg)

# type, shape, price, brands, categories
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

added = 0
for kind, shape, price, brands, categories in TYPES:
    for category in categories:
        for (style, colour, extra), brand in zip(STYLES, brands):
            name = f"{style} {kind} ({category})"
            if query("SELECT 1 FROM products WHERE name=?", (name,), one=True):
                continue
            filename = f"{shape}_{colour.lower()}.svg"
            make_image(filename, shape, colour)
            sizes = "Free" if kind == "Saree" else "S,M,L,XL"
            cost = price + extra - (200 if category == "Kids" else 0)
            query("""INSERT INTO products(name,brand,category,price,sizes,colours,image,desc_en,desc_mr)
                VALUES(?,?,?,?,?,?,?,?,?)""", (name, brand, category, cost, sizes, colour, filename,
                f"{style} {kind.lower()} for everyday and festive wear.",
                "रोज आणि सणासुदीला वापरण्यासाठी आरामदायक कपडे."))
            added += 1

# pictures for the six starter products
for pid, shape, colour in [(1, "tshirt", "Black"), (2, "long", "Blue"), (3, "jeans", "Blue"),
                           (4, "long", "White"), (5, "tshirt", "Maroon"), (6, "long", "Blue")]:
    filename = f"{shape}_{colour.lower()}.svg"
    make_image(filename, shape, colour)
    query("UPDATE products SET image=? WHERE id=? AND image=''", (filename, pid))

print("Added", added, "products")