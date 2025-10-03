import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

def init_users():
    """initializes the user page in the database"""
    conn = psycopg2.connect(dbname=os.getenv("DB_NAME"),
                            user=os.getenv("DB_USER"),
                            password=os.getenv("DB_PASSWORD"),
                            host=os.getenv("DB_HOST"),
                            port=os.getenv("DB_PORT")
                            )
    conn.cursor().execute("""
    CREATE TABLE IF NOT EXISTS users (
    phone_num VARCHAR(20) PRIMARY KEY,
    name TEXT,
    address TEXT,
    email TEXT,
    passcode TEXT
    )
    """)
    conn.commit()
    conn.cursor().close()
    conn.close()
    print("user table created")
    return

def init_bookings():
    """initializes the booking page in the database for tracking bookings made"""
    #not ready for production use
    conn = psycopg2.connect(dbname=os.getenv("DB_NAME"),
                            user=os.getenv("DB_USER"),
                            password=os.getenv("DB_PASSWORD"),
                            host=os.getenv("DB_HOST"),
                            port=os.getenv("DB_PORT")
                            )
    conn.cursor().execute("""
        CREATE TABLE IF NOT EXISTS bookings (
        
        )
        """)
    conn.commit()
    conn.cursor().close()
    conn.close()
    print("bookings table created")
    return

if __name__ == "__main__":
    init_users()