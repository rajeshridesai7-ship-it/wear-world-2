import os
from urllib.request import Request, urlopen
from model import db

# PASTE YOUR IMAGE LINKS BETWEEN THE QUOTES
LINKS = {
    "T-Shirt": "",
    "Shirt": "",
    "Jeans": "",
    "Jacket": "",
    "Hoodie": "",
    "Shorts": "",
    "Dress": "",
    "Kurta": "",
    "Saree": "",
}

os.makedirs(os.path.join("static", "uploads"), exist_ok=True)
con = db()
for kind, link in LINKS.items():
    if not link:
        continue
    try:
        req = Request(link, headers={"User-Agent": "Mozilla/5.0"})
        with urlopen(req, timeout=20) as r:
            if not r.headers.get_content_type().startswith("image/"):
                print(kind, ": this is a web page, not an image link")
                continue
            data = r.read()
        photo = kind.lower().replace("-", "") + "_web.jpg"
        with open(os.path.join("static", "uploads", photo), "wb") as f:
            f.write(data)
        cur = con.execute("UPDATE products SET image=? WHERE name LIKE ?",
                          (photo, f"% {kind} (%"))
        print(kind, "->", cur.rowcount, "products updated")
    except Exception as e:
        print(kind, "failed:", e)
con.commit()
con.close()