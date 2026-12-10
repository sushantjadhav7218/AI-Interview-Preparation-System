import mysql.connector

def get_db_connection():
    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password="sushant0619",
        database="Ai_interview_system",
        port=3306
    )
    return connection