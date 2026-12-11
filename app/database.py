
import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash, check_password_hash


# ==================================================
# DATABASE CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BASE_DIR / "learn_geometry.db"


# ==================================================
# DATABASE CONNECTION
# ==================================================

def get_connection():

    connection = sqlite3.connect(DATABASE_PATH)

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# ==================================================
# INITIALISE DATABASE TABLES
# ==================================================

def initialise_database():

    with get_connection() as connection:

        connection.executescript("""

            CREATE TABLE IF NOT EXISTS learners (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                username TEXT NOT NULL UNIQUE,

                password_hash TEXT NOT NULL,

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

            );


            CREATE TABLE IF NOT EXISTS assessment_attempts (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                learner_id INTEGER NOT NULL,

                module_name TEXT NOT NULL,

                topic_name TEXT NOT NULL,

                question_text TEXT NOT NULL,

                learner_answer TEXT NOT NULL,

                correct_answer TEXT NOT NULL,

                is_correct INTEGER NOT NULL,

                score REAL NOT NULL,

                attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (learner_id)
                    REFERENCES learners(id)

            );


            CREATE TABLE IF NOT EXISTS learning_progress (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                learner_id INTEGER NOT NULL,

                module_name TEXT NOT NULL,

                topic_name TEXT NOT NULL,

                completion_status TEXT DEFAULT 'Not Started',

                progress_percentage REAL DEFAULT 0,

                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                UNIQUE (
                    learner_id,
                    module_name,
                    topic_name
                ),

                FOREIGN KEY (learner_id)
                    REFERENCES learners(id)

            );


            CREATE TABLE IF NOT EXISTS quiz_sessions (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                learner_id INTEGER NOT NULL,

                module_name TEXT NOT NULL,

                total_questions INTEGER NOT NULL,

                status TEXT DEFAULT 'In Progress',

                correct_answers INTEGER DEFAULT 0,

                incorrect_answers INTEGER DEFAULT 0,

                percentage REAL DEFAULT 0,

                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                completed_at TIMESTAMP,

                FOREIGN KEY (learner_id)
                    REFERENCES learners(id)

            );


            CREATE TABLE IF NOT EXISTS quiz_responses (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                session_id INTEGER NOT NULL,

                learner_id INTEGER NOT NULL,

                module_name TEXT NOT NULL,

                question_id TEXT NOT NULL,

                topic_name TEXT NOT NULL,

                question_text TEXT NOT NULL,

                learner_answer TEXT NOT NULL,

                correct_answer TEXT NOT NULL,

                is_correct INTEGER NOT NULL,

                attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                UNIQUE (session_id, question_id),

                FOREIGN KEY (session_id)
                    REFERENCES quiz_sessions(id),

                FOREIGN KEY (learner_id)
                    REFERENCES learners(id)

            );

        """)


# ==================================================
# LEARNER REGISTRATION
# ==================================================

def register_learner(username, password):

    password_hash = generate_password_hash(password)

    try:

        with get_connection() as connection:

            connection.execute("""

                INSERT INTO learners (
                    username,
                    password_hash
                )

                VALUES (?, ?)

            """, (username, password_hash))

        return True

    except sqlite3.IntegrityError:

        return False


# ==================================================
# LEARNER AUTHENTICATION
# ==================================================

def authenticate_learner(username, password):

    with get_connection() as connection:

        learner = connection.execute("""

            SELECT *
            FROM learners
            WHERE username = ?

        """, (username,)).fetchone()

    if learner and check_password_hash(
        learner["password_hash"],
        password
    ):

        return dict(learner)

    return None


# ==================================================
# SAVE LEGACY ASSESSMENT ATTEMPT
# ==================================================

def save_assessment_attempt(
    learner_id,
    module_name,
    topic_name,
    question_text,
    learner_answer,
    correct_answer,
    is_correct
):

    score = 1.0 if is_correct else 0.0

    with get_connection() as connection:

        cursor = connection.execute("""

            INSERT INTO assessment_attempts (

                learner_id,
                module_name,
                topic_name,
                question_text,
                learner_answer,
                correct_answer,
                is_correct,
                score

            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?)

        """, (
            learner_id,
            module_name,
            topic_name,
            question_text,
            learner_answer,
            correct_answer,
            int(is_correct),
            score
        ))

        return cursor.lastrowid


# ==================================================
# RETRIEVE LEARNER ASSESSMENT HISTORY
# ==================================================

def get_learner_assessments(learner_id):

    with get_connection() as connection:

        rows = connection.execute("""

            SELECT *
            FROM assessment_attempts
            WHERE learner_id = ?
            ORDER BY attempted_at DESC

        """, (learner_id,)).fetchall()

    return [dict(row) for row in rows]


# ==================================================
# CALCULATE OVERALL LEGACY ASSESSMENT SCORE
# ==================================================

def get_learner_score(learner_id):

    with get_connection() as connection:

        row = connection.execute("""

            SELECT

                COUNT(*) AS total_questions,

                COALESCE(SUM(is_correct), 0)
                    AS correct_answers

            FROM assessment_attempts

            WHERE learner_id = ?

        """, (learner_id,)).fetchone()

    total = row["total_questions"]

    correct = row["correct_answers"]

    percentage = (
        (correct / total) * 100
        if total > 0
        else 0
    )

    return {
        "total_questions": total,
        "correct_answers": correct,
        "percentage": round(percentage, 2)
    }


# ==================================================
# IDENTIFY DIFFICULT TOPICS FROM LEGACY ATTEMPTS
# ==================================================

def get_difficult_topics(learner_id):

    with get_connection() as connection:

        rows = connection.execute("""

            SELECT

                topic_name,

                COUNT(*) AS total_attempts,

                SUM(is_correct) AS correct_answers

            FROM assessment_attempts

            WHERE learner_id = ?

            GROUP BY topic_name

            HAVING COUNT(*) >= 2

        """, (learner_id,)).fetchall()

    difficult_topics = []

    for row in rows:

        total = row["total_attempts"]

        correct = row["correct_answers"] or 0

        percentage = (
            (correct / total) * 100
        )

        if percentage < 60:

            difficult_topics.append({

                "topic_name": row["topic_name"],

                "total_attempts": total,

                "correct_answers": correct,

                "percentage": round(percentage, 2)

            })

    return difficult_topics


# ==================================================
# UPDATE LEARNING PROGRESS
# ==================================================

def update_learning_progress(
    learner_id,
    module_name,
    topic_name,
    completion_status,
    progress_percentage
):

    with get_connection() as connection:

        connection.execute("""

            INSERT INTO learning_progress (

                learner_id,
                module_name,
                topic_name,
                completion_status,
                progress_percentage,
                last_updated

            )

            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)

            ON CONFLICT (
                learner_id,
                module_name,
                topic_name
            )

            DO UPDATE SET

                completion_status = excluded.completion_status,

                progress_percentage =
                    excluded.progress_percentage,

                last_updated = CURRENT_TIMESTAMP

        """, (
            learner_id,
            module_name,
            topic_name,
            completion_status,
            progress_percentage
        ))


# ==================================================
# RETRIEVE LEARNING PROGRESS
# ==================================================

def get_learner_progress(learner_id):

    with get_connection() as connection:

        rows = connection.execute("""

            SELECT *

            FROM learning_progress

            WHERE learner_id = ?

            ORDER BY module_name, topic_name

        """, (learner_id,)).fetchall()

    return [dict(row) for row in rows]


# ==================================================
# CREATE A NEW QUIZ SESSION
# ==================================================

def create_quiz_session(
    learner_id,
    module_name,
    total_questions
):

    with get_connection() as connection:

        cursor = connection.execute("""

            INSERT INTO quiz_sessions (

                learner_id,
                module_name,
                total_questions,
                status

            )

            VALUES (?, ?, ?, 'In Progress')

        """, (
            learner_id,
            module_name,
            total_questions
        ))

        return cursor.lastrowid


# ==================================================
# SAVE AN INDIVIDUAL QUIZ RESPONSE
# ==================================================

def save_quiz_response(
    session_id,
    learner_id,
    module_name,
    question_id,
    topic_name,
    question_text,
    learner_answer,
    correct_answer,
    is_correct
):

    try:

        with get_connection() as connection:

            quiz = connection.execute("""

                SELECT *

                FROM quiz_sessions

                WHERE id = ?
                AND learner_id = ?

            """, (
                session_id,
                learner_id
            )).fetchone()

            if not quiz:

                raise ValueError(
                    "Quiz session does not exist."
                )

            if quiz["status"] != "In Progress":

                raise ValueError(
                    "This quiz session is already completed."
                )

            cursor = connection.execute("""

                INSERT INTO quiz_responses (

                    session_id,
                    learner_id,
                    module_name,
                    question_id,
                    topic_name,
                    question_text,
                    learner_answer,
                    correct_answer,
                    is_correct

                )

                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)

            """, (
                session_id,
                learner_id,
                module_name,
                question_id,
                topic_name,
                question_text,
                learner_answer,
                correct_answer,
                int(is_correct)
            ))

            return cursor.lastrowid

    except sqlite3.IntegrityError:

        raise ValueError(
            "This question has already been answered."
        )


# ==================================================
# RETRIEVE QUIZ RESULTS
# ==================================================

def get_quiz_results(session_id, learner_id):

    with get_connection() as connection:

        quiz = connection.execute("""

            SELECT *

            FROM quiz_sessions

            WHERE id = ?
            AND learner_id = ?

        """, (
            session_id,
            learner_id
        )).fetchone()

        if not quiz:
            return None

        response_rows = connection.execute("""

            SELECT *

            FROM quiz_responses

            WHERE session_id = ?
            AND learner_id = ?

            ORDER BY id ASC

        """, (
            session_id,
            learner_id
        )).fetchall()

        topic_rows = connection.execute("""

            SELECT

                topic_name,

                COUNT(*) AS total_questions,

                SUM(is_correct) AS correct_answers

            FROM quiz_responses

            WHERE session_id = ?
            AND learner_id = ?

            GROUP BY topic_name

            ORDER BY MIN(id)

        """, (
            session_id,
            learner_id
        )).fetchall()

    responses = [
        dict(row) for row in response_rows
    ]

    topic_results = []

    for row in topic_rows:

        total = row["total_questions"]

        correct = row["correct_answers"] or 0

        percentage = (
            (correct / total) * 100
            if total > 0
            else 0
        )

        topic_results.append({

            "topic_name": row["topic_name"],

            "total_questions": total,

            "correct_answers": correct,

            "incorrect_answers": total - correct,

            "percentage": round(percentage, 2)

        })

    return {

        "session_id": quiz["id"],

        "learner_id": quiz["learner_id"],

        "module_name": quiz["module_name"],

        "total_questions": quiz["total_questions"],

        "correct_answers": quiz["correct_answers"],

        "incorrect_answers": quiz["incorrect_answers"],

        "percentage": quiz["percentage"],

        "status": quiz["status"],

        "started_at": quiz["started_at"],

        "completed_at": quiz["completed_at"],

        "responses": responses,

        "topic_results": topic_results

    }


# ==================================================
# COMPLETE QUIZ SESSION
# ==================================================

def complete_quiz_session(session_id, learner_id):

    with get_connection() as connection:

        quiz = connection.execute("""

            SELECT *

            FROM quiz_sessions

            WHERE id = ?
            AND learner_id = ?

        """, (
            session_id,
            learner_id
        )).fetchone()

        if not quiz:

            raise ValueError(
                "Quiz session could not be found."
            )

        if quiz["status"] == "Completed":

            # Return the existing result if already completed.
            pass

        else:

            response_count = connection.execute("""

                SELECT COUNT(*) AS total

                FROM quiz_responses

                WHERE session_id = ?
                AND learner_id = ?

            """, (
                session_id,
                learner_id
            )).fetchone()["total"]

            if response_count != quiz["total_questions"]:

                raise ValueError(
                    "Please answer all questions before completing the quiz."
                )

            score_row = connection.execute("""

                SELECT

                    COUNT(*) AS total,

                    COALESCE(SUM(is_correct), 0)
                        AS correct

                FROM quiz_responses

                WHERE session_id = ?
                AND learner_id = ?

            """, (
                session_id,
                learner_id
            )).fetchone()

            total = score_row["total"]

            correct = score_row["correct"]

            incorrect = total - correct

            percentage = (
                (correct / total) * 100
                if total > 0
                else 0
            )

            connection.execute("""

                UPDATE quiz_sessions

                SET

                    status = 'Completed',

                    correct_answers = ?,

                    incorrect_answers = ?,

                    percentage = ?,

                    completed_at = CURRENT_TIMESTAMP

                WHERE id = ?
                AND learner_id = ?

            """, (
                correct,
                incorrect,
                round(percentage, 2),
                session_id,
                learner_id
            ))

    results = get_quiz_results(
        session_id,
        learner_id
    )

    return results


# ==================================================
# UPDATE TOPIC MASTERY
# ==================================================

def update_topic_mastery(
    learner_id,
    module_name,
    topic_name
):

    with get_connection() as connection:

        row = connection.execute("""

            SELECT

                COUNT(*) AS total_questions,

                COALESCE(SUM(qr.is_correct), 0)
                    AS correct_answers

            FROM quiz_responses qr

            INNER JOIN quiz_sessions qs

                ON qr.session_id = qs.id

            WHERE

                qr.learner_id = ?

                AND qr.module_name = ?

                AND qr.topic_name = ?

                AND qs.status = 'Completed'

        """, (
            learner_id,
            module_name,
            topic_name
        )).fetchone()

    total = row["total_questions"]

    correct = row["correct_answers"]

    percentage = (
        (correct / total) * 100
        if total > 0
        else 0
    )

    percentage = round(percentage, 2)

    if percentage >= 80:

        completion_status = "Completed"

    elif total > 0:

        completion_status = "In Progress"

    else:

        completion_status = "Not Started"

    update_learning_progress(
        learner_id=learner_id,
        module_name=module_name,
        topic_name=topic_name,
        completion_status=completion_status,
        progress_percentage=percentage
    )

    return {

        "topic_name": topic_name,

        "total_questions": total,

        "correct_answers": correct,

        "percentage": percentage,

        "completion_status": completion_status

    }


# ==================================================
# RETRIEVE LEARNER QUIZ HISTORY
# ==================================================

def get_learner_quiz_history(learner_id):

    with get_connection() as connection:

        rows = connection.execute("""

            SELECT *

            FROM quiz_sessions

            WHERE learner_id = ?

            ORDER BY started_at DESC

        """, (learner_id,)).fetchall()

    return [

        {

            "session_id": row["id"],

            "module_name": row["module_name"],

            "total_questions": row["total_questions"],

            "correct_answers": row["correct_answers"],

            "incorrect_answers": row["incorrect_answers"],

            "percentage": row["percentage"],

            "status": row["status"],

            "started_at": row["started_at"],

            "completed_at": row["completed_at"]

        }

        for row in rows

    ]


# ==================================================
# DIRECT DATABASE INITIALISATION
# ==================================================

if __name__ == "__main__":

    initialise_database()

    print("Learn Geometry database initialised successfully.")

    print(f"Database location: {DATABASE_PATH}")
