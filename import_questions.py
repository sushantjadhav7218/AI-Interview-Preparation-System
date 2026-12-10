import pandas as pd
from db import get_db_connection


EXCEL_FILE = "AI_Interview_Question_Bank_120.xlsx"


def import_questions():

    try:

        # Read Excel
        df = pd.read_excel(EXCEL_FILE)

        print("Excel loaded successfully.")
        print("Total questions:", len(df))

        required_columns = [
            "question_id","role","language","category","topic","difficulty","question_type","question","expected_answer","keywords"
        ]

        # Check columns
        missing_columns = [
            col for col in required_columns
            if col not in df.columns
        ]

        if missing_columns:

            print("Missing columns:")
            print(missing_columns)

            return

        conn = get_db_connection()
        cursor = conn.cursor()

        insert_query = """
            INSERT INTO questions
            (question_id,role,language,category,topic,difficulty,question_type,question,expected_answer,keywords
            )
            VALUES
            (
            %s,%s,%s,%s,%s,%s,%s,%s,%s,%s
            )
            ON DUPLICATE KEY UPDATE
                role = VALUES(role),
                language = VALUES(language),
                category = VALUES(category),
                topic = VALUES(topic),
                difficulty = VALUES(difficulty),
                question_type = VALUES(question_type),
                question = VALUES(question),
                expected_answer = VALUES(expected_answer),
                keywords = VALUES(keywords)
        """

        count = 0

        for _, row in df.iterrows():

            values = (
                int(row["question_id"]),
                str(row["role"]),
                str(row["language"]),
                str(row["category"]),
                str(row["topic"]),
                str(row["difficulty"]),
                str(row["question_type"]),
                str(row["question"]),
                str(row["expected_answer"]),
                str(row["keywords"])
            )

            cursor.execute(insert_query, values)

            count += 1

        conn.commit()

        cursor.close()
        conn.close()

        print("--------------------------------")
        print("IMPORT SUCCESSFUL")
        print("--------------------------------")
        print("Questions imported:", count)

    except Exception as e:

        print("--------------------------------")
        print("IMPORT ERROR")
        print("--------------------------------")
        print(e)


if __name__ == "__main__":
    import_questions()