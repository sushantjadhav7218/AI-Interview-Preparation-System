from db import get_db_connection
import random


# ============================================================
# QUESTION ENGINE
# ============================================================

def get_interview_questions(
        role,
        language,
        total_questions=10,
        include_hr=True,
        difficulty=None
):
    """
    Professional Interview Question Selection Engine.

    Parameters
    ----------
    role : str
        Selected job role.

    language : str
        Selected programming language.

    total_questions : int
        Number of questions requested by student.

    include_hr : bool
        Whether HR questions should be included.

    difficulty : str or None
        Beginner / Intermediate / Advanced.
        If None, questions are selected across all levels.

    Returns
    -------
    list
        List of selected interview questions.
    """

    # --------------------------------------------------------
    # VALIDATE QUESTION COUNT
    # --------------------------------------------------------

    try:

        total_questions = int(total_questions)

    except (TypeError, ValueError):

        total_questions = 10

    if total_questions < 1:

        total_questions = 10

    # --------------------------------------------------------
    # DATABASE
    # --------------------------------------------------------

    conn = None
    cursor = None

    try:

        conn = get_db_connection()

        cursor = conn.cursor(dictionary=True)

        selected_questions = []

        used_question_ids = set()

        # ====================================================
        # CASE 1: DIFFICULTY SPECIFIC INTERVIEW
        # ====================================================

        if difficulty:

            query = """
                SELECT
                    question_id,
                    role,
                    language,
                    category,
                    topic,
                    difficulty,
                    question_type,
                    question,
                    expected_answer,
                    keywords

                FROM questions

                WHERE role = %s
                AND language = %s
                AND category IN ('Technical', 'Coding')
                AND difficulty = %s

                ORDER BY RAND()

                LIMIT %s
            """

            cursor.execute(
                query,
                (
                    role,
                    language,
                    difficulty,
                    total_questions
                )
            )

            questions = cursor.fetchall()

            for question in questions:

                if question["question_id"] not in used_question_ids:

                    selected_questions.append(question)

                    used_question_ids.add(
                        question["question_id"]
                    )

        # ====================================================
        # CASE 2: NORMAL INTERVIEW
        # ====================================================

        else:

            # ------------------------------------------------
            # Calculate HR questions
            # ------------------------------------------------

            if include_hr:

                hr_count = max(
                    1,
                    round(total_questions * 0.20)
                )

                # Don't allow HR count >= total
                hr_count = min(
                    hr_count,
                    total_questions
                )

            else:

                hr_count = 0

            # ------------------------------------------------
            # Technical + Coding count
            # ------------------------------------------------

            technical_count = (
                total_questions - hr_count
            )

            # =================================================
            # HR QUESTIONS
            # =================================================

            if hr_count > 0:

                cursor.execute("""
                    SELECT
                        question_id,
                        role,
                        language,
                        category,
                        topic,
                        difficulty,
                        question_type,
                        question,
                        expected_answer,
                        keywords

                    FROM questions

                    WHERE role = %s

                    AND category = 'HR'

                    ORDER BY RAND()

                    LIMIT %s
                """, (
                    role,
                    hr_count
                ))

                hr_questions = cursor.fetchall()

                for question in hr_questions:

                    if question["question_id"] not in used_question_ids:

                        selected_questions.append(question)

                        used_question_ids.add(
                            question["question_id"]
                        )

            # =================================================
            # TECHNICAL + CODING QUESTIONS
            # =================================================

            if technical_count > 0:

                cursor.execute("""
                    SELECT
                        question_id,
                        role,
                        language,
                        category,
                        topic,
                        difficulty,
                        question_type,
                        question,
                        expected_answer,
                        keywords

                    FROM questions

                    WHERE role = %s

                    AND language = %s

                    AND category IN (
                        'Technical',
                        'Coding'
                    )

                    ORDER BY RAND()

                    LIMIT %s
                """, (
                    role,
                    language,
                    technical_count
                ))

                technical_questions = cursor.fetchall()

                for question in technical_questions:

                    if question["question_id"] not in used_question_ids:

                        selected_questions.append(question)

                        used_question_ids.add(
                            question["question_id"]
                        )

        # ====================================================
        # IF NOT ENOUGH QUESTIONS
        # ====================================================

        if len(selected_questions) < total_questions:

            remaining = (
                total_questions
                - len(selected_questions)
            )

            # ------------------------------------------------
            # Fetch additional questions
            # ------------------------------------------------

            if language:

                cursor.execute("""
                    SELECT
                        question_id,
                        role,
                        language,
                        category,
                        topic,
                        difficulty,
                        question_type,
                        question,
                        expected_answer,
                        keywords

                    FROM questions

                    WHERE role = %s

                    AND language = %s

                    AND category IN (
                        'Technical',
                        'Coding'
                    )

                    ORDER BY RAND()

                    LIMIT %s
                """, (
                    role,
                    language,
                    remaining * 2
                ))

                additional_questions = cursor.fetchall()

                for question in additional_questions:

                    if question["question_id"] not in used_question_ids:

                        selected_questions.append(question)

                        used_question_ids.add(
                            question["question_id"]
                        )

                    if len(selected_questions) >= total_questions:

                        break

        # ====================================================
        # FINAL RANDOMIZATION
        # ====================================================

        random.shuffle(selected_questions)

        # ====================================================
        # FINAL LIMIT
        # ====================================================

        selected_questions = selected_questions[
            :total_questions
        ]

        # ====================================================
        # DEBUG INFORMATION
        # ====================================================

        print("\n========================================")
        print("QUESTION ENGINE")
        print("========================================")

        print("Role:", role)

        print("Language:", language)

        print("Requested:", total_questions)

        print(
            "Selected:",
            len(selected_questions)
        )

        print(
            "Question IDs:",
            [
                q["question_id"]
                for q in selected_questions
            ]
        )

        print("========================================\n")

        return selected_questions

    # ========================================================
    # ERROR
    # ========================================================

    except Exception as e:

        print("\n========================================")
        print("QUESTION ENGINE ERROR")
        print("========================================")

        print(e)

        print("========================================\n")

        return []

    # ========================================================
    # CLOSE DATABASE
    # ========================================================

    finally:

        if cursor:

            cursor.close()

        if conn:

            conn.close()