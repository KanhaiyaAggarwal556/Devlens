from sqlalchemy import text
from app.database.connection import engine

try:
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))
        print("Database connection successful.")
        print("Result:", result.fetchone())
except Exception as e:
    print("Database connection failed.")
    print("Error:", e)