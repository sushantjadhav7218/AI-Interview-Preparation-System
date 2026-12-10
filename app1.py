from flask import (
    Flask,
    request,
    session,
    redirect,
    url_for,
    render_template,
    flash,
    jsonify,
    send_file
)

from db import get_db_connection
from question_engine import get_interview_questions

# IMPORTANT:
# Your actual file name is answer_evalutor.py
from ai_engine.answer_evalutor import AnswerEvaluator

import io


# =========================================================
# FLASK CONFIGURATION
# =========================================================

app = Flask(__name__)

app.secret_key = "ai_interview_secret_key_2026"


# =========================================================
# AI EVALUATOR
# =========================================================

evaluator = AnswerEvaluator()


# =========================================================
# HOME
# =========================================================

@app.route("/")
def home():
    return render_template("index.html")


# =========================================================
# REGISTER
# =========================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "GET":
        return render_template("register.html")

    fullname = request.form.get("fullname", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not fullname or not email or not password:

        flash(
            "All fields are required.",
            "danger"
        )

        return redirect(url_for("register"))

    conn = None
    cursor = None

    try:

        conn = get_db_connection()

        cursor = conn.cursor(dictionary=True)

        # Check existing email
        cursor.execute(
            """
            SELECT id
            FROM users
            WHERE email = %s
            """,
            (email,)
        )

        existing_user = cursor.fetchone()

        if existing_user:

            flash(
                "Email already registered.",
                "danger"
            )

            return redirect(url_for("register"))

        # Insert user
        cursor.execute(
            """
            INSERT INTO users
            (
                full_name,
                email,
                password
            )
            VALUES
            (
                %s,
                %s,
                %s
            )
            """,
            (
                fullname,
                email,
                password
            )
        )

        conn.commit()

        flash(
            "Registration successful! Please login.",
            "success"
        )

        return redirect(url_for("login"))

    except Exception as e:

        print(
            "REGISTER ERROR:",
            type(e).__name__,
            str(e)
        )

        if conn:
            conn.rollback()

        flash(
            "Registration failed.",
            "danger"
        )

        return redirect(url_for("register"))

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()


# =========================================================
# LOGIN
# =========================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get(
        "email",
        ""
    ).strip().lower()

    password = request.form.get(
        "password",
        ""
    )

    if not email or not password:

        flash(
            "Email and password are required.",
            "danger"
        )

        return redirect(url_for("login"))

    conn = None
    cursor = None

    try:

        conn = get_db_connection()

        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT *
            FROM users
            WHERE email = %s
            AND password = %s
            """,
            (
                email,
                password
            )
        )

        user = cursor.fetchone()

        if not user:

            flash(
                "Invalid email or password.",
                "danger"
            )

            return redirect(url_for("login"))

        session.clear()

        session["user_id"] = user["id"]

        session["full_name"] = user.get(
            "full_name",
            "Student"
        )

        flash(
            "Login successful!",
            "success"
        )

        return redirect(url_for("dashboard"))

    except Exception as e:

        print(
            "LOGIN ERROR:",
            type(e).__name__,
            str(e)
        )

        flash(
            "Unable to login.",
            "danger"
        )

        return redirect(url_for("login"))

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()


# =========================================================
# DASHBOARD
# =========================================================

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = None
    cursor = None

    try:

        conn = get_db_connection()

        cursor = conn.cursor(dictionary=True)

        user_id = session["user_id"]

        # Total interviews
        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM interviews
            WHERE user_id = %s
            """,
            (user_id,)
        )

        row = cursor.fetchone()

        total_interviews = (
            row["total"]
            if row
            else 0
        )

        # Average score
        cursor.execute(
            """
            SELECT
                COALESCE(
                    AVG(ia.score),
                    0
                ) AS average_score
            FROM interview_answer ia
            INNER JOIN interviews i
                ON ia.interview_id = i.interview_id
            WHERE i.user_id = %s
            """,
            (user_id,)
        )

        row = cursor.fetchone()

        average_score = round(
            float(
                row["average_score"]
                if row
                else 0
            ),
            1
        )

        # Best score
        cursor.execute(
            """
            SELECT
                COALESCE(
                    MAX(ia.score),
                    0
                ) AS best_score
            FROM interview_answer ia
            INNER JOIN interviews i
                ON ia.interview_id = i.interview_id
            WHERE i.user_id = %s
            """,
            (user_id,)
        )

        row = cursor.fetchone()

        best_score = round(
            float(
                row["best_score"]
                if row
                else 0
            ),
            1
        )

        # Recent interview
        cursor.execute(
            """
            SELECT
                i.interview_id,
                i.role,
                i.language,
                i.difficulty,
                i.total_questions,
                COALESCE(
                    AVG(ia.score),
                    0
                ) AS score
            FROM interviews i
            LEFT JOIN interview_answer ia
                ON i.interview_id = ia.interview_id
            WHERE i.user_id = %s
            GROUP BY
                i.interview_id,
                i.role,
                i.language,
                i.difficulty,
                i.total_questions
            ORDER BY
                i.interview_id DESC
            LIMIT 1
            """,
            (user_id,)
        )

        recent_interview = cursor.fetchone()

        if recent_interview:

            recent_interview["score"] = round(
                float(
                    recent_interview["score"] or 0
                ),
                1
            )

        return render_template(
            "dashboard.html",
            full_name=session.get(
                "full_name",
                "Student"
            ),
            total_interviews=total_interviews,
            average_score=average_score,
            best_score=best_score,
            recent_interview=recent_interview
        )

    except Exception as e:

        print(
            "DASHBOARD ERROR:",
            type(e).__name__,
            str(e)
        )

        flash(
            "Unable to load dashboard.",
            "danger"
        )

        return redirect(url_for("login"))

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()


# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
def logout():

    session.clear()

    flash(
        "Logged out successfully.",
        "success"
    )

    return redirect(url_for("home"))


# =========================================================
# START INTERVIEW
# =========================================================

@app.route("/interview", methods=["POST"])
def start_interview():

    if "user_id" not in session:
        return redirect(url_for("login"))

    role = request.form.get(
        "role",
        ""
    ).strip()

    language = request.form.get(
        "language",
        ""
    ).strip()

    difficulty = request.form.get(
        "difficulty",
        "Beginner"
    ).strip()

    try:

        total_questions = int(
            request.form.get(
                "total_questions",
                10
            )
        )

    except (ValueError, TypeError):

        total_questions = 10

    # Limit
    total_questions = max(
        1,
        min(
            total_questions,
            30
        )
    )

    if not role or not language:

        flash(
            "Please select role and programming language.",
            "warning"
        )

        return redirect(url_for("dashboard"))

    conn = None
    cursor = None

    try:

        # Get questions
        questions = get_interview_questions(
            role=role,
            language=language,
            difficulty=difficulty,
            total_questions=total_questions
        )

        if not questions:

            flash(
                "No questions found for the selected options.",
                "danger"
            )

            return redirect(url_for("dashboard"))

        # Remove duplicates
        unique_questions = []

        question_ids = set()

        for q in questions:

            question_id = q.get("question_id")

            if question_id is None:
                continue

            if question_id not in question_ids:

                unique_questions.append(q)

                question_ids.add(question_id)

        # Limit
        unique_questions = unique_questions[
            :total_questions
        ]

        if not unique_questions:

            flash(
                "No valid questions found.",
                "danger"
            )

            return redirect(url_for("dashboard"))

        # Database
        conn = get_db_connection()

        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO interviews
            (
                user_id,
                role,
                language,
                difficulty,
                total_questions
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s
            )
            """,
            (
                session["user_id"],
                role,
                language,
                difficulty,
                len(unique_questions)
            )
        )

        conn.commit()

        interview_id = cursor.lastrowid

        # Session
        session["interview_id"] = interview_id

        session["questions"] = unique_questions

        session["current_question"] = 0

        session.modified = True

        return redirect(
            url_for("question")
        )

    except Exception as e:

        print(
            "START INTERVIEW ERROR:",
            type(e).__name__,
            str(e)
        )

        if conn:
            conn.rollback()

        flash(
            "Unable to start interview.",
            "danger"
        )

        return redirect(url_for("dashboard"))

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()


# =========================================================
# RECORD VIOLATION
# IMPORTANT:
# This route MUST be outside start_interview()
# =========================================================

@app.route("/record-violation", methods=["POST"])
def record_violation():

    if "user_id" not in session:

        return jsonify({
            "success": False,
            "message": "Unauthorized"
        }), 401

    data = request.get_json(
        silent=True
    ) or {}

    violation_type = data.get(
        "violation_type",
        "Unknown"
    )

    violation_message = data.get(
        "violation_message",
        ""
    )

    interview_id = session.get(
        "interview_id"
    )

    if not interview_id:

        return jsonify({
            "success": False,
            "message": "No active interview"
        }), 400

    conn = None
    cursor = None

    try:

        conn = get_db_connection()

        cursor = conn.cursor(
            dictionary=True
        )

        # Current count
        cursor.execute(
            """
            SELECT
                violation_count
            FROM interviews
            WHERE interview_id = %s
            AND user_id = %s
            """,
            (
                interview_id,
                session["user_id"]
            )
        )

        interview = cursor.fetchone()

        if not interview:

            return jsonify({
                "success": False,
                "message": "Interview not found"
            }), 404

        current_count = int(
            interview.get(
                "violation_count",
                0
            ) or 0
        )

        # Already cancelled
        if current_count >= 3:

            return jsonify({
                "success": True,
                "cancelled": True,
                "violation_count": 3
            })

        # Increment
        new_count = current_count + 1

        # Save violation
        cursor.execute(
            """
            INSERT INTO interview_violations
            (
                interview_id,
                violation_type,
                violation_message
            )
            VALUES
            (
                %s,
                %s,
                %s
            )
            """,
            (
                interview_id,
                violation_type,
                violation_message
            )
        )

        # Update count
        cursor.execute(
            """
            UPDATE interviews
            SET violation_count = %s
            WHERE interview_id = %s
            AND user_id = %s
            """,
            (
                new_count,
                interview_id,
                session["user_id"]
            )
        )

        cancelled = False

        # Cancel after 3 violations
        if new_count >= 3:

            cursor.execute(
                """
                UPDATE interviews
                SET status = 'Cancelled'
                WHERE interview_id = %s
                AND user_id = %s
                """,
                (
                    interview_id,
                    session["user_id"]
                )
            )

            cancelled = True

        conn.commit()

        return jsonify({
            "success": True,
            "cancelled": cancelled,
            "violation_count": new_count
        })

    except Exception as e:

        if conn:
            conn.rollback()

        print(
            "VIOLATION ERROR:",
            type(e).__name__,
            str(e)
        )

        return jsonify({
            "success": False,
            "message": "Unable to record violation"
        }), 500

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()


# =========================================================
# QUESTION PAGE
# =========================================================

@app.route("/question", methods=["GET", "POST"])
def question():

    if "user_id" not in session:
        return redirect(url_for("login"))

    questions = session.get(
        "questions",
        []
    )

    current = session.get(
        "current_question",
        0
    )

    if not questions:

        flash(
            "No active interview found.",
            "warning"
        )

        return redirect(url_for("dashboard"))

    # Finished
    if current >= len(questions):

        return redirect(
            url_for(
                "result",
                interview_id=session.get(
                    "interview_id"
                )
            )
        )

    current_question = questions[current]

    # =====================================================
    # POST ANSWER
    # =====================================================

    if request.method == "POST":

        student_answer = request.form.get(
            "student_answer",
            ""
        ).strip()

        if not student_answer:

            flash(
                "Please enter your answer.",
                "warning"
            )

            return redirect(url_for("question"))

        conn = None
        cursor = None

        try:

            # =================================================
            # AI EVALUATION
            # =================================================

            try:

                print("\n========== QUESTION DATA ==========")

                print(
                    "Question:",
                    current_question.get(
                        "question",
                        ""
                    )
                )

                print(
                    "Expected Answer:",
                    current_question.get(
                        "expected_answer",
                        ""
                    )
                )

                print(
                    "Keywords:",
                    current_question.get(
                        "keywords",
                        ""
                    )
                )

                print(
                    "Student Answer:",
                    student_answer
                )

                print(
                    "===================================\n"
                )

                result = evaluator.evaluate_answer(

                    role=current_question.get(
                        "role",
                        ""
                    ),

                    difficulty=current_question.get(
                        "difficulty",
                        ""
                    ),

                    question=current_question.get(
                        "question",
                        ""
                    ),

                    expected_answer=current_question.get(
                        "expected_answer",
                        ""
                    ),

                    keywords=current_question.get(
                        "keywords",
                        ""
                    ),

                    student_answer=student_answer
                )

            except Exception as e:

                print(
                    "AI EVALUATION ERROR:",
                    type(e).__name__,
                    str(e)
                )

                result = {

                    "score": 0,

                    "correct": False,

                    "strengths": [],

                    "weaknesses": [],

                    "missing_topics": [],

                    "improved_answer": "",

                    "feedback":
                        "AI evaluation failed."
                }

            # =================================================
            # SAFE SCORE
            # =================================================

            try:

                score = float(
                    result.get(
                        "score",
                        0
                    )
                )

            except (ValueError, TypeError):

                score = 0

            score = max(
                0,
                min(
                    score,
                    100
                )
            )

            # =================================================
            # CORRECT
            # =================================================

            correct = result.get(
                "correct",
                False
            )

            # =================================================
            # VALUES
            # =================================================

            strengths = result.get(
                "strengths",
                []
            )

            weaknesses = result.get(
                "weaknesses",
                []
            )

            missing_topics = result.get(
                "missing_topics",
                []
            )

            improved_answer = result.get(
                "improved_answer",
                ""
            )

            feedback = result.get(
                "feedback",
                ""
            )

            # =================================================
            # LIST TO STRING
            # =================================================

            if isinstance(
                strengths,
                list
            ):

                strengths = ", ".join(
                    str(x)
                    for x in strengths
                )

            else:

                strengths = str(
                    strengths or ""
                )

            if isinstance(
                weaknesses,
                list
            ):

                weaknesses = ", ".join(
                    str(x)
                    for x in weaknesses
                )

            else:

                weaknesses = str(
                    weaknesses or ""
                )

            if isinstance(
                missing_topics,
                list
            ):

                missing_topics = ", ".join(
                    str(x)
                    for x in missing_topics
                )

            else:

                missing_topics = str(
                    missing_topics or ""
                )

            improved_answer = str(
                improved_answer or ""
            )

            feedback = str(
                feedback or ""
            )

            # =================================================
            # DATABASE
            # =================================================

            conn = get_db_connection()

            cursor = conn.cursor()

            cursor.execute(
                """
                INSERT INTO interview_answer
                (
                    interview_id,
                    question_id,
                    student_answer,
                    score,
                    correct,
                    strengths,
                    weaknesses,
                    missing_topics,
                    improved_answer,
                    feedback
                )
                VALUES
                (
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s
                )
                """,
                (
                    session.get(
                        "interview_id"
                    ),

                    current_question.get(
                        "question_id"
                    ),

                    student_answer,

                    score,

                    1 if correct else 0,

                    strengths,

                    weaknesses,

                    missing_topics,

                    improved_answer,

                    feedback
                )
            )

            conn.commit()

            # =================================================
            # NEXT QUESTION
            # =================================================

            session["current_question"] = (
                current + 1
            )

            session.modified = True

            # Finished
            if session["current_question"] >= len(
                questions
            ):

                return redirect(
                    url_for(
                        "result",
                        interview_id=session.get(
                            "interview_id"
                        )
                    )
                )

            return redirect(
                url_for("question")
            )

        except Exception as e:

            print(
                "SAVE ANSWER ERROR:",
                type(e).__name__,
                str(e)
            )

            if conn:
                conn.rollback()

            flash(
                "Unable to save your answer.",
                "danger"
            )

            return redirect(url_for("question"))

        finally:

            if cursor:
                cursor.close()

            if conn:
                conn.close()

    # =====================================================
    # DISPLAY QUESTION
    # =====================================================

    return render_template(
        "question.html",

        question=current_question,

        current_question=current + 1,

        total_questions=len(
            questions
        ),

        full_name=session.get(
            "full_name",
            "Student"
        ),

        user={
            "full_name": session.get(
                "full_name",
                "Student"
            )
        }
    )


# =========================================================
# RESULT
# =========================================================

@app.route("/result")
def result():

    if "user_id" not in session:
        return redirect(url_for("login"))

    interview_id = request.args.get(
        "interview_id",
        type=int
    )

    if not interview_id:

        interview_id = session.get(
            "interview_id"
        )

    if not interview_id:

        flash(
            "Interview result not found.",
            "danger"
        )

        return redirect(url_for("dashboard"))

    conn = None
    cursor = None

    try:

        conn = get_db_connection()

        cursor = conn.cursor(
            dictionary=True
        )

        user_id = session["user_id"]

        # Interview
        cursor.execute(
            """
            SELECT
                interview_id,
                user_id,
                role,
                language,
                difficulty,
                total_questions
            FROM interviews
            WHERE interview_id = %s
            AND user_id = %s
            """,
            (
                interview_id,
                user_id
            )
        )

        interview = cursor.fetchone()

        if not interview:

            flash(
                "Interview result not found.",
                "danger"
            )

            return redirect(url_for("history"))

        # Answers
        cursor.execute(
            """
            SELECT
                question_id,
                student_answer,
                score,
                correct,
                strengths,
                weaknesses,
                missing_topics,
                improved_answer,
                feedback
            FROM interview_answer
            WHERE interview_id = %s
            ORDER BY question_id
            """,
            (
                interview_id,
            )
        )

        answers = cursor.fetchall()

        total_questions = (
            interview.get(
                "total_questions"
            )
            or len(answers)
        )

        attempted_questions = len(
            answers
        )

        # Score
        total_score = 0

        for answer in answers:

            try:

                score = float(
                    answer.get(
                        "score"
                    ) or 0
                )

            except (ValueError, TypeError):

                score = 0

            score = max(
                0,
                min(
                    score,
                    100
                )
            )

            total_score += score

        if attempted_questions > 0:

            technical_score = round(
                total_score /
                attempted_questions,
                1
            )

        else:

            technical_score = 0

        # Correct
        correct_answers = 0

        for answer in answers:

            correct = answer.get(
                "correct"
            )

            if (
                correct == 1
                or correct is True
                or str(correct).lower()
                in [
                    "1",
                    "true",
                    "yes"
                ]
            ):

                correct_answers += 1

        # Accuracy
        if attempted_questions > 0:

            answer_accuracy = round(
                (
                    correct_answers /
                    attempted_questions
                ) * 100,
                1
            )

        else:

            answer_accuracy = 0

        overall_score = technical_score

        # Strengths
        strengths = []

        for answer in answers:

            value = answer.get(
                "strengths"
            )

            if not value:
                continue

            for item in str(value).split(","):

                item = item.strip()

                if not item:
                    continue

                if not any(
                    item.lower()
                    == existing.lower()
                    for existing in strengths
                ):

                    strengths.append(item)

        strengths = strengths[:5]

        # Weaknesses
        weaknesses = []

        for answer in answers:

            value = answer.get(
                "weaknesses"
            )

            if not value:
                continue

            for item in str(value).split(","):

                item = item.strip()

                if not item:
                    continue

                if not any(
                    item.lower()
                    == existing.lower()
                    for existing in weaknesses
                ):

                    weaknesses.append(item)

        weaknesses = weaknesses[:5]

        # Recommendation
        if overall_score >= 80:

            recommendation = (
                "Excellent performance. "
                "You demonstrated strong "
                "technical knowledge. "
                "Continue practicing "
                "advanced problems."
            )

        elif overall_score >= 60:

            recommendation = (
                "Good performance. "
                "Continue improving "
                "your technical concepts "
                "and answer clarity."
            )

        elif overall_score >= 40:

            recommendation = (
                "Average performance. "
                "Focus on core concepts "
                "and regular practice."
            )

        else:

            recommendation = (
                "More preparation is "
                "recommended. Focus on "
                "programming fundamentals "
                "and coding practice."
            )

        return render_template(
            "result.html",

            full_name=session.get(
                "full_name",
                "Student"
            ),

            interview_id=interview_id,

            role=interview.get(
                "role",
                "Software Developer"
            ),

            language=interview.get(
                "language",
                "Not Specified"
            ),

            difficulty=interview.get(
                "difficulty",
                "Not Specified"
            ),

            total_questions=total_questions,

            attempted_questions=
                attempted_questions,

            correct_answers=
                correct_answers,

            overall_score=
                overall_score,

            technical_score=
                technical_score,

            answer_accuracy=
                answer_accuracy,

            strengths=strengths,

            weaknesses=weaknesses,

            recommendation=
                recommendation,

            answers=answers
        )

    except Exception as e:

        print(
            "RESULT ERROR:",
            type(e).__name__,
            str(e)
        )

        flash(
            "Unable to load result.",
            "danger"
        )

        return redirect(url_for("dashboard"))

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()


# =========================================================
# HISTORY
# =========================================================

@app.route("/history")
def history():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = None
    cursor = None

    try:

        conn = get_db_connection()

        cursor = conn.cursor(
            dictionary=True
        )

        user_id = session["user_id"]

        cursor.execute(
            """
            SELECT
                interview_id,
                role,
                language,
                difficulty,
                total_questions,
                interview_date
            FROM interviews
            WHERE user_id = %s
            ORDER BY interview_date DESC
            """,
            (user_id,)
        )

        interviews = cursor.fetchall()

        for interview in interviews:

            interview_id = interview[
                "interview_id"
            ]

            cursor.execute(
                """
                SELECT
                    question_id,
                    score,
                    correct
                FROM interview_answer
                WHERE interview_id = %s
                """,
                (
                    interview_id,
                )
            )

            answers = cursor.fetchall()

            attempted_questions = len(
                answers
            )

            total_score = 0

            correct_answers = 0

            for answer in answers:

                try:

                    score = float(
                        answer.get(
                            "score"
                        ) or 0
                    )

                except (ValueError, TypeError):

                    score = 0

                score = max(
                    0,
                    min(
                        score,
                        100
                    )
                )

                total_score += score

                correct = answer.get(
                    "correct"
                )

                if (
                    correct == 1
                    or correct is True
                    or str(correct).lower()
                    in [
                        "1",
                        "true",
                        "yes"
                    ]
                ):

                    correct_answers += 1

            if attempted_questions > 0:

                overall_score = round(
                    total_score /
                    attempted_questions,
                    1
                )

                answer_accuracy = round(
                    (
                        correct_answers /
                        attempted_questions
                    ) * 100,
                    1
                )

            else:

                overall_score = 0
                answer_accuracy = 0

            total_questions = (
                interview.get(
                    "total_questions"
                )
                or 0
            )

            if attempted_questions == 0:

                status = "Not Started"

            elif attempted_questions < total_questions:

                status = "Incomplete"

            else:

                status = "Completed"

            interview[
                "attempted_questions"
            ] = attempted_questions

            interview[
                "correct_answers"
            ] = correct_answers

            interview[
                "overall_score"
            ] = overall_score

            interview[
                "technical_score"
            ] = overall_score

            interview[
                "answer_accuracy"
            ] = answer_accuracy

            interview[
                "status"
            ] = status

        completed = [
            item
            for item in interviews
            if item["status"] == "Completed"
        ]

        total_interviews = len(
            interviews
        )

        if completed:

            average_score = round(
                sum(
                    item["overall_score"]
                    for item in completed
                )
                /
                len(completed),
                1
            )

            best_score = max(
                item["overall_score"]
                for item in completed
            )

        else:

            average_score = 0
            best_score = 0

        return render_template(
            "history.html",

            full_name=session.get(
                "full_name",
                "Student"
            ),

            interviews=interviews,

            total_interviews=
                total_interviews,

            average_score=
                average_score,

            best_score=
                best_score
        )

    except Exception as e:

        print(
            "HISTORY ERROR:",
            type(e).__name__,
            str(e)
        )

        if conn:
            conn.rollback()

        flash(
            "Unable to load interview history.",
            "danger"
        )

        return redirect(url_for("dashboard"))

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()


# =========================================================
# DOWNLOAD RESULT
# =========================================================

@app.route("/download-result/<int:interview_id>")
def download_result(interview_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = None
    cursor = None

    try:

        conn = get_db_connection()

        cursor = conn.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT
                interview_id,
                role,
                language,
                difficulty,
                total_questions
            FROM interviews
            WHERE interview_id = %s
            AND user_id = %s
            """,
            (
                interview_id,
                session["user_id"]
            )
        )

        interview = cursor.fetchone()

        if not interview:

            flash(
                "Interview result not found.",
                "danger"
            )

            return redirect(url_for("history"))

        cursor.execute(
            """
            SELECT
                score,
                correct
            FROM interview_answer
            WHERE interview_id = %s
            """,
            (
                interview_id,
            )
        )

        answers = cursor.fetchall()

        total_score = 0

        correct_answers = 0

        for answer in answers:

            try:

                score = float(
                    answer.get(
                        "score"
                    ) or 0
                )

            except (ValueError, TypeError):

                score = 0

            total_score += score

            correct = answer.get(
                "correct"
            )

            if (
                correct == 1
                or correct is True
                or str(correct).lower()
                in [
                    "1",
                    "true",
                    "yes"
                ]
            ):

                correct_answers += 1

        attempted = len(
            answers
        )

        if attempted:

            overall_score = round(
                total_score /
                attempted,
                1
            )

            accuracy = round(
                (
                    correct_answers /
                    attempted
                ) * 100,
                1
            )

        else:

            overall_score = 0
            accuracy = 0

        report = f"""
AI INTERVIEW SYSTEM
====================

Student:
{session.get("full_name", "Student")}

Interview ID:
{interview_id}

Role:
{interview.get("role", "N/A")}

Programming Language:
{interview.get("language", "N/A")}

Difficulty:
{interview.get("difficulty", "N/A")}

Total Questions:
{interview.get("total_questions", 0)}

Attempted Questions:
{attempted}

Correct Answers:
{correct_answers}

Overall Score:
{overall_score}%

Answer Accuracy:
{accuracy}%

====================
END OF RESULT
====================
"""

        file_data = io.BytesIO(
            report.encode("utf-8")
        )

        file_data.seek(0)

        return send_file(
            file_data,

            as_attachment=True,

            download_name=(
                f"interview_result_"
                f"{interview_id}.txt"
            ),

            mimetype="text/plain"
        )

    except Exception as e:

        print(
            "DOWNLOAD RESULT ERROR:",
            type(e).__name__,
            str(e)
        )

        flash(
            "Unable to download result.",
            "danger"
        )

        return redirect(
            url_for(
                "result",
                interview_id=interview_id
            )
        )

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()


# =========================================================
# PROFILE
# =========================================================

@app.route("/profile")
def profile():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = None
    cursor = None

    try:

        conn = get_db_connection()

        cursor = conn.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT
                id,
                full_name,
                email,
                user_type,
                college,
                branch,
                graduation_year,
                created_at
            FROM users
            WHERE id = %s
            """,
            (
                session["user_id"],
            )
        )

        user = cursor.fetchone()

        if not user:

            flash(
                "User account not found.",
                "danger"
            )

            return redirect(url_for("logout"))

        return render_template(
            "profile.html",
            user=user
        )

    except Exception as e:

        print(
            "PROFILE ERROR:",
            type(e).__name__,
            str(e)
        )

        if conn:
            conn.rollback()

        flash(
            "Unable to load your profile.",
            "danger"
        )

        return redirect(url_for("dashboard"))

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()


# =========================================================
# EDIT PROFILE
# =========================================================

@app.route("/edit-profile", methods=["GET", "POST"])
def edit_profile():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = None
    cursor = None

    try:

        conn = get_db_connection()

        cursor = conn.cursor(
            dictionary=True
        )

        user_id = session["user_id"]

        # Get user
        cursor.execute(
            """
            SELECT
                id,
                full_name,
                email,
                user_type,
                college,
                branch,
                graduation_year
            FROM users
            WHERE id = %s
            """,
            (
                user_id,
            )
        )

        user = cursor.fetchone()

        if not user:

            flash(
                "User account not found.",
                "danger"
            )

            return redirect(url_for("logout"))

        # =================================================
        # UPDATE
        # =================================================

        if request.method == "POST":

            full_name = request.form.get(
                "full_name",
                ""
            ).strip()

            email = request.form.get(
                "email",
                ""
            ).strip().lower()

            user_type = request.form.get(
                "user_type",
                ""
            ).strip()

            college = request.form.get(
                "college",
                ""
            ).strip()

            branch = request.form.get(
                "branch",
                ""
            ).strip()

            graduation_year = request.form.get(
                "graduation_year",
                ""
            ).strip()

            # Basic validation
            if not full_name:

                flash(
                    "Full name is required.",
                    "warning"
                )

                return render_template(
                    "edit_profile.html",
                    user=user
                )

            if not email:

                flash(
                    "Email address is required.",
                    "warning"
                )

                return render_template(
                    "edit_profile.html",
                    user=user
                )

            if (
                "@" not in email
                or "." not in email
            ):

                flash(
                    "Please enter a valid email address.",
                    "warning"
                )

                return render_template(
                    "edit_profile.html",
                    user=user
                )

            allowed_types = [
                "Student",
                "Working Professional",
                "Job Seeker",
                "Other"
            ]

            if user_type not in allowed_types:

                flash(
                    "Please select a valid user type.",
                    "warning"
                )

                return render_template(
                    "edit_profile.html",
                    user=user
                )

            # Student
            if user_type == "Student":

                if not college:

                    flash(
                        "College is required for students.",
                        "warning"
                    )

                    return render_template(
                        "edit_profile.html",
                        user=user
                    )

                if not branch:

                    flash(
                        "Branch is required for students.",
                        "warning"
                    )

                    return render_template(
                        "edit_profile.html",
                        user=user
                    )

                if not graduation_year:

                    flash(
                        "Graduation year is required for students.",
                        "warning"
                    )

                    return render_template(
                        "edit_profile.html",
                        user=user
                    )

                try:

                    graduation_year = int(
                        graduation_year
                    )

                except ValueError:

                    flash(
                        "Graduation year must be a valid number.",
                        "warning"
                    )

                    return render_template(
                        "edit_profile.html",
                        user=user
                    )

            else:

                college = None
                branch = None
                graduation_year = None

            # Duplicate email
            cursor.execute(
                """
                SELECT id
                FROM users
                WHERE email = %s
                AND id != %s
                """,
                (
                    email,
                    user_id
                )
            )

            existing_user = cursor.fetchone()

            if existing_user:

                flash(
                    "This email address is already registered.",
                    "danger"
                )

                return render_template(
                    "edit_profile.html",
                    user=user
                )

            # Update
            cursor.execute(
                """
                UPDATE users
                SET
                    full_name = %s,
                    email = %s,
                    user_type = %s,
                    college = %s,
                    branch = %s,
                    graduation_year = %s
                WHERE id = %s
                """,
                (
                    full_name,
                    email,
                    user_type,
                    college,
                    branch,
                    graduation_year,
                    user_id
                )
            )

            conn.commit()

            session["full_name"] = full_name

            flash(
                "Profile updated successfully!",
                "success"
            )

            return redirect(
                url_for("profile")
            )

        return render_template(
            "edit_profile.html",
            user=user
        )

    except Exception as e:

        print(
            "EDIT PROFILE ERROR:",
            type(e).__name__,
            str(e)
        )

        if conn:
            conn.rollback()

        flash(
            "Unable to update your profile.",
            "danger"
        )

        return redirect(url_for("profile"))

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()


# =========================================================
# CANCEL INTERVIEW
# =========================================================

@app.route("/cancel_interview")
def cancel_interview():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    interview_id = session.get(
        "interview_id"
    )

    if interview_id:

        conn = None
        cursor = None

        try:

            conn = get_db_connection()

            cursor = conn.cursor()

            cursor.execute(
                """
                UPDATE interviews
                SET status = 'Cancelled'
                WHERE interview_id = %s
                AND user_id = %s
                """,
                (
                    interview_id,
                    session["user_id"]
                )
            )

            conn.commit()

        except Exception as e:

            print(
                "CANCEL INTERVIEW ERROR:",
                type(e).__name__,
                str(e)
            )

            if conn:
                conn.rollback()

        finally:

            if cursor:
                cursor.close()

            if conn:
                conn.close()

    # Clear interview session
    session.pop(
        "interview_id",
        None
    )

    session.pop(
        "questions",
        None
    )

    session.pop(
        "current_question",
        None
    )

    return render_template(
        "interview_cancelled.html"
    )


# =========================================================
# 404 ERROR
# =========================================================

@app.errorhandler(404)
def page_not_found(error):

    return render_template(
        "404.html"
    ), 404


# =========================================================
# 500 ERROR
# =========================================================

@app.errorhandler(500)
def internal_server_error(error):

    print(
        "500 ERROR:",
        error
    )

    return render_template(
        "404.html"
    ), 500


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":

    app.run(
        debug=True
    )