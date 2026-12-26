import os
from model import db

TYPES = {"tshirt": "T-Shirt", "shirt": "Shirt", "jeans": "Jeans", "jacket": "Jacket",
         "hoodie": "Hoodie", "shorts": "Shorts", "dress": "Dress",
         "kurta": "Kurta", "saree": "Saree"}

con = db()
for file, kind in TYPES.items():
    photo = f"{file}.jpg"
    if os.path.exists(os.path.join("static", "uploads", photo)):
        cur = con.execute("UPDATE products SET image=? WHERE name LIKE ?",
                          (photo, f"% {kind} (%"))
        print(photo, "->", cur.rowcount, "products")
    else:
        print("Missing:", photo)
con.commit()
con.close()