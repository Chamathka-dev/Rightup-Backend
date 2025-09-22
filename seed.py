
import sqlite3

DB_PATH = "servicehub.db"
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()
c.execute("DELETE FROM providers")
c.execute("DELETE FROM categories")

categories = [
    ("Plumbing", "wrench"),
    ("Electrical", "zap"),
    ("Painting", "palette"),
    ("Cleaning", "sparkles"),
    ("Landscaping", "leaf"),
    ("Handyman", "tool"),
    ("Automotive", "car"),
    ("Security", "shield")
]
c.executemany("INSERT INTO categories(name, icon) VALUES (?, ?)", categories)

def cents(x): return int(x*100)

providers = [
    ("Mike Johnson", "Plumbing Services", "Plumbing", 4.9, 127, "Downtown, City Center", "Responds in 30 minutes",
     "Professional plumber with 10+ years experience. Specializing in emergency repairs, installations, and maintenance.",
     cents(75), "https://images.unsplash.com/photo-1544005313-94ddf0286df2?q=80&w=1200&auto=format&fit=crop", 1),
    ("Sarah Williams", "Electrical Services", "Electrical", 4.8, 89, "North District", "Responds in 1 hour",
     "Licensed electrician offering residential and commercial electrical services. Available for emergencies 24/7.",
     cents(85), "https://images.unsplash.com/photo-1544006659-f0b21884ce1d?q=80&w=1200&auto=format&fit=crop", 1),
    ("David Chen", "House Cleaning", "Cleaning", 4.7, 203, "West Side", "Responds in 2 hours",
     "Professional cleaning service with eco-friendly products. Regular and deep cleaning available.",
     cents(45), "https://images.unsplash.com/photo-1607746882042-944635dfe10e?q=80&w=1200&auto=format&fit=crop", 1),
]

# map category names to ids
c.execute("SELECT id, name FROM categories")
cat_map = {name: cid for (cid, name) in c.fetchall()}

rows = []
for p in providers:
    name, service, cat, rating, reviews, district, response_time, bio, rate_cents, photo, verified = p
    rows.append((name, service, cat_map[cat], rating, reviews, district, response_time, bio, rate_cents, photo, verified))

c.executemany("""
INSERT INTO providers (name, service, category_id, rating, reviews, district, response_time, bio, starting_rate_cents, photo_url, verified)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
""", rows)

conn.commit()
conn.close()
print("Seeded database.")
