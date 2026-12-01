import sqlite3

def get_connection():
    connection = sqlite3.connect("monopoly.db")
    connection.row_factory = sqlite3.Row
    return connection

def get_all_properties():
    connection = get_connection()

    properties = connection.execute(
        "SELECT * FROM properties"
    ).fetchall()

    connection.close()

    return properties
