
from database import get_connection

assets = [
    ("Ghost Protocol", "Berlin", 85000),
    ("Blackout", "Prague", 120000),
    ("Red Ledger", "London", 45000),
    ("Dead Drop", "Moscow", 12000),
    ("Spectre", "Singapore", 210000),
    ("Lazarus", "Seoul", 75000),
    ("Nightfall", "Zurich", 180000),
    ("Phantom", "Vienna", 95000),
    ("Glasshouse", "Tokyo", 65000),
    ("Zero Hour", "Warsaw", 250000),
    ("Cold Storage", "Geneva", 300000),
    ("Ashfall", "Istanbul", 40000),
    ("Vanta", "Dubai", 175000),
    ("Undertow", "Amsterdam", 30000),
    ("Crown Jewel", "New York", 500000),
]

connection = get_connection()

connection.executemany(
    """
    INSERT INTO properties (name, location, price)
    VALUES (?, ?, ?)
    """,
    assets
)

connection.commit()
connection.close()

print("inventory initialized.")
