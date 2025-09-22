
from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
from datetime import datetime

app = Flask(__name__)
CORS(app)

DB_PATH = "servicehub.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        icon TEXT DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS providers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        service TEXT NOT NULL,
        category_id INTEGER,
        rating REAL DEFAULT 0,
        reviews INTEGER DEFAULT 0,
        district TEXT DEFAULT '',
        response_time TEXT DEFAULT '',
        bio TEXT DEFAULT '',
        starting_rate_cents INTEGER DEFAULT 0,
        photo_url TEXT DEFAULT '',
        verified INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (category_id) REFERENCES categories(id)
    );
    """)
    conn.commit()
    conn.close()

@app.before_first_request
def setup():
    init_db()

def row_to_dict(row):
    return {k: row[k] for k in row.keys()}

@app.get("/api/health")
def health():
    return {"ok": True, "ts": datetime.utcnow().isoformat() + "Z"}

@app.get("/api/categories")
def list_categories():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM categories ORDER BY name ASC")
    rows = [row_to_dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(rows)

@app.get("/api/providers")
def list_providers():
    q = request.args.get("q", "").strip().lower()
    category = request.args.get("category")
    location = request.args.get("location", "").strip().lower()
    limit = int(request.args.get("limit", 50))

    conn = get_db()
    cur = conn.cursor()
    query = """
        SELECT p.*, c.name as category
        FROM providers p
        LEFT JOIN categories c ON p.category_id = c.id
        WHERE 1=1
    """
    params = []
    if category:
        query += " AND c.name = ?"
        params.append(category)
    if q:
        query += " AND (lower(p.name) LIKE ? OR lower(p.service) LIKE ? OR lower(p.bio) LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like])
    if location:
        query += " AND lower(p.district) LIKE ?"
        params.append(f"%{location}%")

    query += " ORDER BY p.rating DESC, p.reviews DESC LIMIT ?"
    params.append(limit)
    cur.execute(query, params)
    rows = [row_to_dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(rows)

@app.get("/api/providers/<int:pid>")
def get_provider(pid):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT p.*, c.name as category
        FROM providers p
        LEFT JOIN categories c ON p.category_id = c.id
        WHERE p.id = ?
    """, (pid,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return {"error": "Not found"}, 404
    return row_to_dict(row)

@app.post("/api/providers")
def create_provider():
    data = request.get_json() or {}
    required = ["name", "service", "category"]
    missing = [k for k in required if not data.get(k)]
    if missing:
        return {"error": f"Missing fields: {', '.join(missing)}"}, 400

    conn = get_db()
    cur = conn.cursor()

    # ensure category exists
    cur.execute("SELECT id FROM categories WHERE name = ?", (data["category"],))
    cat = cur.fetchone()
    if not cat:
        cur.execute("INSERT INTO categories(name) VALUES (?)", (data["category"],))
        category_id = cur.lastrowid
    else:
        category_id = cat["id"]

    cur.execute("""
        INSERT INTO providers
        (name, service, category_id, rating, reviews, district, response_time, bio, starting_rate_cents, photo_url, verified)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data["name"],
        data["service"],
        category_id,
        float(data.get("rating", 0)),
        int(data.get("reviews", 0)),
        data.get("district", ""),
        data.get("response_time", ""),
        data.get("bio", ""),
        int(float(data.get("starting_rate", 0)) * 100),
        data.get("photo_url", ""),
        1 if data.get("verified") else 0
    ))
    conn.commit()
    pid = cur.lastrowid
    conn.close()
    return {"id": pid}, 201

@app.put("/api/providers/<int:pid>")
def update_provider(pid):
    data = request.get_json() or {}
    fields = {
        "name": data.get("name"),
        "service": data.get("service"),
        "rating": data.get("rating"),
        "reviews": data.get("reviews"),
        "district": data.get("district"),
        "response_time": data.get("response_time"),
        "bio": data.get("bio"),
        "starting_rate_cents": int(float(data.get("starting_rate", 0)) * 100) if "starting_rate" in data else None,
        "photo_url": data.get("photo_url"),
        "verified": 1 if data.get("verified") else 0 if "verified" in data else None
    }
    set_clause = ", ".join([f"{k} = ?" for k, v in fields.items() if v is not None])
    params = [v for v in fields.values() if v is not None]

    if "category" in data:
        conn = get_db(); cur = conn.cursor()
        cur.execute("SELECT id FROM categories WHERE name = ?", (data["category"],))
        cat = cur.fetchone()
        if not cat:
            cur.execute("INSERT INTO categories(name) VALUES (?)", (data["category"],))
            category_id = cur.lastrowid
        else:
            category_id = cat["id"]
        set_clause += ", category_id = ?"
        params.append(category_id)
        conn.commit(); conn.close()

    if not set_clause:
        return {"error": "No fields to update"}, 400

    conn = get_db(); cur = conn.cursor()
    params.append(pid)
    cur.execute(f"UPDATE providers SET {set_clause} WHERE id = ?", params)
    conn.commit(); conn.close()
    return {"ok": True}

@app.delete("/api/providers/<int:pid>")
def delete_provider(pid):
    conn = get_db(); cur = conn.cursor()
    cur.execute("DELETE FROM providers WHERE id = ?", (pid,))
    conn.commit(); conn.close()
    return {"ok": True}

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5050, debug=True)
