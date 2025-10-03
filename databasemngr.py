# import boto3
import psycopg2
import os
from dotenv import load_dotenv
from psycopg2.extras import RealDictCursor
load_dotenv()
DEBUG = os.getenv("DATABASE_DEBUG") == 'True'
if DEBUG:
    print("database operator in debug mode")

# dynamodb = boto3.resource('dynamodb')
# table = dynamodb.Table('Users')

def add_user(name, phone_num, address, email="", passcode="", testcode=""):
    """adds a user to the postgres DB"""
    if DEBUG:
        print(f"adding user into the db with info:\n name-{name}\n phone number-{phone_num}\n address-{address}\n email-{email}\n")
    conn = psycopg2.connect(dbname=os.getenv("DB_NAME"),
                            user=os.getenv("DB_USER"),
                            password=os.getenv("DB_PASSWORD"),
                            host=os.getenv("DB_HOST"),
                            port=os.getenv("DB_PORT")
                            )
    conn.autocommit = True
    conn.cursor().execute("""
    INSERT INTO users (phone_num, name, address, email, passcode)
    VALUES (%s, %s, %s, %s, %s)
    ON CONFLICT (phone_num) DO UPDATE
    SET name = EXCLUDED.name,
        address = EXCLUDED.address,
        email = EXCLUDED.email,
        passcode = EXCLUDED.passcode""", (phone_num, name, address, email, passcode))
    conn.commit()
    conn.cursor().close()
    conn.close()
    return

def user_get_info(phone_num, testcode=""):
    """function to get user info from the database"""
    if DEBUG:
        print(f"getting user info for user: {phone_num}")
    conn = psycopg2.connect(dbname=os.getenv("DB_NAME"),
                            user=os.getenv("DB_USER"),
                            password=os.getenv("DB_PASSWORD"),
                            host=os.getenv("DB_HOST"),
                            port=os.getenv("DB_PORT")
                            )
    conn.autocommit = True
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    cursor.execute("SELECT name, address, email, passcode FROM users where phone_num = %s", (phone_num,))
    row = cursor.fetchone()
    conn.commit()
    cursor.close()
    conn.close()
    if row:
        if DEBUG:
            print("user info:")
            print(row)
        return row
    return None

def delete_user(phone_num, testcode=""):
    """removes a user from the postgres DB"""
    conn = psycopg2.connect(dbname=os.getenv("DB_NAME"),
                            user=os.getenv("DB_USER"),
                            password=os.getenv("DB_PASSWORD"),
                            host=os.getenv("DB_HOST"),
                            port=os.getenv("DB_PORT")
                            )
    conn.autocommit = True
    conn.cursor().execute("DELETE FROM users WHERE phone_num = %s", (phone_num,))
    conn.commit()
    conn.cursor().close()
    conn.close()
    return

# def change_address(phone_num, new_address, testcode=""):
#     item = user_get_info(phone_num, testcode)
#     if item:
#         table.update_item(
#             Key={"phone_num": phone_num},
#             UpdateExpression="SET address = :a",
#             ExpressionAttributeValues={":a": new_address}
#         )
#     return

def check_db():
    """Checks if the DB is running and connection is stable"""
    if DEBUG:
        print("checking Database")
    try:
        # Attempt to connect to the database
        connection = psycopg2.connect(dbname=os.getenv("DB_NAME"),
                                user=os.getenv("DB_USER"),
                                password=os.getenv("DB_PASSWORD"),
                                host=os.getenv("DB_HOST"),
                                port=os.getenv("DB_PORT")
                                )
        cursor = connection.cursor()
        cursor.execute("SELECT 1")  # Simple query to test the connection
        cursor.fetchone()
        print("Database connection successful.")
    except psycopg2.OperationalError as e:
        # Handle connection errors
        print(f"Database connection failed: {e}")
        raise SystemExit(
            "Exiting application due to database connection failure.")
    finally:
        # Ensure the connection is closed
        if connection:
            cursor.close()
            connection.close()