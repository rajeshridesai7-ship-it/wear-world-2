import sqlite3

def db():
    con = sqlite3.connect("wearworld_v2.db")   # new database, avoids old columns
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = db()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT,
        email TEXT UNIQUE, password TEXT);
    CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, name TEXT, brand TEXT,
        category TEXT, price REAL, colour TEXT, sizes TEXT, image TEXT,
        desc_en TEXT, desc_mr TEXT, sold INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT,
        phone TEXT, address TEXT, items TEXT, total REAL, payment TEXT,
        upi_ref TEXT, status TEXT);
    """)
    con.close()