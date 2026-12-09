"""Persistent account storage for the next MVP iteration."""
import hashlib
import hmac
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

DB = Path(os.environ.get("APP_DB", str(Path.home() / ".rede-imobiliaria" / "app.sqlite3")))

@contextmanager
def connection():
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB, timeout=10)
    con.row_factory = sqlite3.Row
    try:
        con.execute("PRAGMA foreign_keys=ON")
        with con:
            yield con
    finally:
        con.close()

def init():
    with connection() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL, salt TEXT NOT NULL, password_hash TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sessions (
            token_hash TEXT PRIMARY KEY, account_id INTEGER NOT NULL REFERENCES accounts(id),
            expires INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS listings (
            id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL REFERENCES accounts(id),
            kind TEXT NOT NULL CHECK(kind IN ('offer','demand')),
            mode TEXT NOT NULL CHECK(mode IN ('Venda','Locação')),
            property_type TEXT NOT NULL, city TEXT NOT NULL,
            price_cents INTEGER NOT NULL CHECK(price_cents > 0),
            rooms INTEGER NOT NULL CHECK(rooms >= 0),
            area INTEGER NOT NULL CHECK(area >= 0),
            description TEXT NOT NULL
        );
        """)

def password_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600000).hex()

def register(email, name, password):
    email = email.strip().lower()
    name = name.strip()
    if not (3 <= len(email) <= 254 and email.count("@") == 1 and 1 <= len(name) <= 100 and 12 <= len(password) <= 128):
        raise ValueError("Invalid account fields")
    salt = secrets.token_hex(16)
    digest = password_hash(password, salt)
    with connection() as con:
        cursor = con.execute("INSERT INTO accounts(email,name,salt,password_hash) VALUES(?,?,?,?)", (email,name,salt,digest))
        return cursor.lastrowid

def login(email, password):
    if len(password) > 128 or len(email) > 254:
        return None
    with connection() as con:
        row = con.execute("SELECT * FROM accounts WHERE email=?", (email.strip().lower(),)).fetchone()
        salt = row["salt"] if row else "00" * 16
        digest = password_hash(password, salt)
        if not row or not hmac.compare_digest(digest, row["password_hash"]):
            return None
        token = secrets.token_urlsafe(32)
        con.execute("DELETE FROM sessions WHERE expires<=?", (int(time.time()),))
        con.execute("INSERT INTO sessions VALUES(?,?,?)", (token_digest(token),row["id"],int(time.time())+86400))
        return token

def token_digest(token):
    return hashlib.sha256(token.encode()).hexdigest()

def account(token):
    with connection() as con:
        row = con.execute("SELECT a.id,a.email,a.name FROM accounts a JOIN sessions s ON a.id=s.account_id WHERE s.token_hash=? AND s.expires>?", (token_digest(token),int(time.time()))).fetchone()
        return dict(row) if row else None

def logout(token):
    with connection() as con:
        con.execute("DELETE FROM sessions WHERE token_hash=?", (token_digest(token),))

def add_listing(owner_id, data):
    kind, mode, typ, city, desc = (data[k] for k in ("kind","mode","property_type","city","description"))
    price, rooms, area = (data[k] for k in ("price_cents","rooms","area"))
    if kind not in ("offer","demand") or mode not in ("Venda","Locação") or typ not in ("Casa","Apartamento","Terreno","Comercial","Fazenda"):
        raise ValueError("Invalid listing type")
    if not isinstance(city,str) or not 1<=len(city.strip())<=80 or not isinstance(desc,str) or len(desc)>500:
        raise ValueError("Invalid text")
    if any(type(v) is not int for v in (price,rooms,area)) or not 0<price<=10**13 or not 0<=rooms<=1000 or not 0<=area<=10**9:
        raise ValueError("Invalid numeric fields")
    with connection() as con:
        return con.execute("INSERT INTO listings(owner_id,kind,mode,property_type,city,price_cents,rooms,area,description) VALUES(?,?,?,?,?,?,?,?,?)",(owner_id,kind,mode,typ,city.strip(),price,rooms,area,desc)).lastrowid

def own_listings(owner_id):
    with connection() as con:
        return [dict(r) for r in con.execute("SELECT * FROM listings WHERE owner_id=? ORDER BY id DESC",(owner_id,))]

def delete_listing(owner_id, listing_id):
    with connection() as con:
        return con.execute("DELETE FROM listings WHERE owner_id=? AND id=?",(owner_id,listing_id)).rowcount == 1

def matches(owner_id):
    with connection() as con:
        rows=con.execute("""SELECT o.id AS offer_id,d.id AS demand_id,o.mode,o.property_type,o.city,
        o.price_cents,d.price_cents AS budget_cents,o.rooms,o.area,
        70 + CASE WHEN o.rooms>=d.rooms THEN 15 ELSE 0 END + CASE WHEN o.area>=d.area THEN 15 ELSE 0 END AS score
        FROM listings o JOIN listings d ON o.kind='offer' AND d.kind='demand'
        AND o.owner_id<>d.owner_id AND o.mode=d.mode AND o.property_type=d.property_type
        AND lower(o.city)=lower(d.city) AND o.price_cents<=d.price_cents
        WHERE o.owner_id=? OR d.owner_id=? ORDER BY score DESC,o.id,d.id LIMIT 200""",(owner_id,owner_id))
        return [dict(r) for r in rows]
