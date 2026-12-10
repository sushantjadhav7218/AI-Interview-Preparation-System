from db import get_db_connection

try:
    conn = get_db_connection()

    if conn.is_connected():
        print("✅ MySQL Connected Successfully!")

    conn.close()

except Exception as e:
    print("❌", e)