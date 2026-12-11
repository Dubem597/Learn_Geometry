
from pathlib import Path
from functools import wraps
import os
import re
import secrets
import hmac

from flask import (
    Flask,
    jsonify,
    render_template,
    request,
    redirect,
    url_for,
    session,
    abort
)

from ontology_engine import (
    load_ontology,
    get_shapes,
    get_learning_modules,
    get_formulas
)

from database import (
    initialise_database,
    register_learner,
    authenticate_learner,
    save_assessment_attempt,
    get_learner_assessments,
    get_learner_score,
    get_difficult_topics,
    update_learning_progress,
    get_learner_progress,
    update_topic_mastery,
    create_quiz_session,
    save_quiz_response,
    complete_quiz_session,
    get_quiz_results,
    get_learner_quiz_history
)


# ==================================================
# APPLICATION CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates"),
    static_folder=str(BASE_DIR / "static")
)

app.config["SECRET_KEY"] = os.environ.get(
    "LEARN_GEOMETRY_SECRET_KEY",
    secrets.token_hex(32)
)

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = False
app.config["PERMANENT_SESSION_LIFETIME"] = 3600


# ==================================================
# DATABASE AND ONTOLOGY INITIALISATION
# ==================================================

initialise_database()

ontology = load_ontology()


# ==================================================
# QUIZ CONFIGURATION
# THREE QUESTIONS PER SHAPE
# ==================================================

MODULE_NAME = "Understanding 2D Shapes"

QUIZ_QUESTIONS = [

    # ----------------------------------------------
    # SQUARE
    # ----------------------------------------------

    {
        "id": "square_1",
        "topic": "Square",
        "question": "How many equal sides does a square have?",
        "options": [
            "2 sides",
            "3 sides",
            "4 sides",
            "5 sides"
        ],
        "correct_index": 2,
        "correct_answer": "4 sides",
        "explanation": (
            "Correct! A square has four sides, "
            "and all four sides are equal."
        ),
        "hint": (
            "Remember that a square has four sides, "
            "and each side has the same length."
        )
    },

    {
        "id": "square_2",
        "topic": "Square",
        "question": "How many corners does a square have?",
        "options": [
            "2 corners",
            "3 corners",
            "4 corners",
            "5 corners"
        ],
        "correct_index": 2,
        "correct_answer": "4 corners",
        "explanation": (
            "Correct! A square has four corners, "
            "also called vertices."
        ),
        "hint": (
            "Count the points where the four sides meet."
        )
    },

    {
        "id": "square_3",
        "topic": "Square",
        "question": (
            "If one side of a square is 5 cm long, "
            "how long is each of its other sides?"
        ),
        "options": [
            "2 cm",
            "3 cm",
            "5 cm",
            "10 cm"
        ],
        "correct_index": 2,
        "correct_answer": "5 cm",
        "explanation": (
            "Correct! All four sides of a square "
            "have the same length."
        ),
        "hint": (
            "Remember that every side of a square "
            "must have an equal length."
        )
    },

    # ----------------------------------------------
    # RECTANGLE
    # ----------------------------------------------

    {
        "id": "rectangle_1",
        "topic": "Rectangle",
        "question": "Which sides of a rectangle are equal?",
        "options": [
            "All four sides",
            "Opposite sides",
            "Only one side",
            "No sides"
        ],
        "correct_index": 1,
        "correct_answer": "Opposite sides",
        "explanation": (
            "Correct! The opposite sides of a rectangle "
            "are equal in length."
        ),
        "hint": (
            "Look at the two sides facing each other. "
            "These are the equal sides."
        )
    },

    {
        "id": "rectangle_2",
        "topic": "Rectangle",
        "question": "How many corners does a rectangle have?",
        "options": [
            "2 corners",
            "3 corners",
            "4 corners",
            "5 corners"
        ],
        "correct_index": 2,
        "correct_answer": "4 corners",
        "explanation": (
            "Correct! A rectangle has four corners."
        ),
        "hint": (
            "Count the four points where its sides meet."
        )
    },

    {
        "id": "rectangle_3",
        "topic": "Rectangle",
        "question": (
            "A rectangle has a length of 8 cm "
            "and a width of 4 cm. What is its length?"
        ),
        "options": [
            "4 cm",
            "6 cm",
            "8 cm",
            "12 cm"
        ],
        "correct_index": 2,
        "correct_answer": "8 cm",
        "explanation": (
            "Correct! The length is 8 cm, while "
            "the width is 4 cm."
        ),
        "hint": (
            "The question already gives you the length "
            "and the width. Look for the length."
        )
    },

    # ----------------------------------------------
    # TRIANGLE
    # ----------------------------------------------

    {
        "id": "triangle_1",
        "topic": "Triangle",
        "question": "How many sides does a triangle have?",
        "options": [
            "2 sides",
            "3 sides",
            "4 sides",
            "5 sides"
        ],
        "correct_index": 1,
        "correct_answer": "3 sides",
        "explanation": (
            "Correct! A triangle has three straight sides."
        ),
        "hint": (
            "The word triangle is associated with "
            "a shape that has three sides."
        )
    },

    {
        "id": "triangle_2",
        "topic": "Triangle",
        "question": "How many corners does a triangle have?",
        "options": [
            "1 corner",
            "2 corners",
            "3 corners",
            "4 corners"
        ],
        "correct_index": 2,
        "correct_answer": "3 corners",
        "explanation": (
            "Correct! A triangle has three corners, "
            "also called vertices."
        ),
        "hint": (
            "Each of its three sides meets another "
            "side at a corner."
        )
    },

    {
        "id": "triangle_3",
        "topic": "Triangle",
        "question": (
            "Which of these shapes has three straight sides?"
        ),
        "options": [
            "Circle",
            "Square",
            "Triangle",
            "Rectangle"
        ],
        "correct_index": 2,
        "correct_answer": "Triangle",
        "explanation": (
            "Correct! A triangle is the shape "
            "with three straight sides."
        ),
        "hint": (
            "Look for the shape that has exactly "
            "three straight sides."
        )
    },

    # ----------------------------------------------
    # CIRCLE
    # ----------------------------------------------

    {
        "id": "circle_1",
        "topic": "Circle",
        "question": "How many corners does a circle have?",
        "options": [
            "1 corner",
            "2 corners",
            "4 corners",
            "No corners"
        ],
        "correct_index": 3,
        "correct_answer": "No corners",
        "explanation": (
            "Correct! A circle has no corners "
            "because its boundary is curved."
        ),
        "hint": (
            "A circle has a curved boundary rather "
            "than straight sides meeting at corners."
        )
    },

    {
        "id": "circle_2",
        "topic": "Circle",
        "question": "What is the boundary of a circle like?",
        "options": [
            "Straight",
            "Curved",
            "Square-shaped",
            "Triangular"
        ],
        "correct_index": 1,
        "correct_answer": "Curved",
        "explanation": (
            "Correct! A circle has a continuous curved boundary."
        ),
        "hint": (
            "Think about the round shape of a coin."
        )
    },

    {
        "id": "circle_3",
        "topic": "Circle",
        "question": "Which object has a circular shape?",
        "options": [
            "A book",
            "A square tile",
            "A round plate",
            "A ruler"
        ],
        "correct_index": 2,
        "correct_answer": "A round plate",
        "explanation": (
            "Correct! A round plate has a circular shape."
        ),
        "hint": (
            "Think of an everyday object that is round."
        )
    }

]


# ==================================================
# CSRF PROTECTION
# ==================================================

@app.before_request
def protect_post_requests():

    if request.method == "POST":

        submitted_token = (
            request.headers.get("X-CSRF-Token")
            or request.form.get("csrf_token")
        )

        session_token = session.get("csrf_token")

        if (
            not submitted_token
            or not session_token
            or not hmac.compare_digest(
                str(submitted_token),
                str(session_token)
            )
        ):
            abort(403)


@app.context_processor
def inject_csrf_token():

    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)

    return {
        "csrf_token": session["csrf_token"]
    }


# ==================================================
# AUTHENTICATION DECORATOR
# ==================================================

def login_required(function):

    @wraps(function)
    def decorated_function(*args, **kwargs):

        if "learner_id" not in session:
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return decorated_function


# ==================================================
# QUIZ QUESTION HELPER
# ==================================================

def get_public_questions():

    return [
        {
            "id": question["id"],
            "topic": question["topic"],
            "question": question["question"],
            "options": question["options"]
        }
        for question in QUIZ_QUESTIONS
    ]


def find_question(question_id):

    for index, question in enumerate(QUIZ_QUESTIONS):

        if question["id"] == question_id:
            return index, question

    return None, None


# ==================================================
# HOME PAGE
# ==================================================

@app.route("/")
def home():

    return render_template("index.html")


# ==================================================
# LEARNER REGISTRATION
# ==================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    error = None

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        if not re.fullmatch(
            r"[A-Za-z0-9_]{3,30}",
            username
        ):

            error = (
                "Username must contain 3 to 30 characters "
                "using only letters, numbers or underscores."
            )

        elif len(password) < 8:

            error = (
                "Password must contain at least 8 characters."
            )

        elif password != confirm_password:

            error = "The passwords do not match."

        else:

            registered = register_learner(
                username,
                password
            )

            if registered:

                return redirect(
                    url_for(
                        "login",
                        registered="1"
                    )
                )

            error = (
                "This username may already exist. "
                "Please choose another username."
            )

    return render_template(
        "register.html",
        error=error
    )


# ==================================================
# LEARNER LOGIN
# ==================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    error = None

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        learner = authenticate_learner(
            username,
            password
        )

        if learner:

            session.clear()

            session["learner_id"] = learner["id"]
            session["username"] = learner["username"]
            session.permanent = True

            return redirect(
                url_for("dashboard")
            )

        error = "Invalid username or password."

    registered = request.args.get("registered")

    success = (
        "Registration successful. You can now log in."
        if registered == "1"
        else None
    )

    return render_template(
        "login.html",
        error=error,
        success=success
    )


# ==================================================
# LEARNER DASHBOARD
# ==================================================

@app.route("/dashboard")
@login_required
def dashboard():

    return render_template(
        "dashboard.html",
        username=session.get("username")
    )


# ==================================================
# 2D SHAPES LEARNING PAGE
# ==================================================

@app.route("/shapes")
@login_required
def shapes_lesson():

    return render_template(
        "shapes.html",
        username=session.get("username")
    )


# ==================================================
# START A NEW QUIZ SESSION
# ==================================================

@app.route("/api/quiz/start", methods=["POST"])
@login_required
def start_quiz():

    try:

        learner_id = session["learner_id"]

        quiz_session_id = create_quiz_session(
            learner_id=learner_id,
            module_name=MODULE_NAME,
            total_questions=len(QUIZ_QUESTIONS)
        )

        return jsonify({
            "success": True,
            "session_id": quiz_session_id,
            "module_name": MODULE_NAME,
            "total_questions": len(QUIZ_QUESTIONS),
            "questions": get_public_questions()
        })

    except Exception:
        app.logger.exception("Unable to start quiz.")

        return jsonify({
            "success": False,
            "error": "Unable to start the quiz. Please try again."
        }), 500


# ==================================================
# SUBMIT AN ANSWER WITHIN A QUIZ SESSION
# ==================================================

@app.route("/api/quiz/answer", methods=["POST"])
@login_required
def submit_quiz_answer():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({
            "success": False,
            "error": "A valid JSON request is required."
        }), 400

    quiz_session_id = data.get("session_id")
    question_id = data.get("question_id")
    answer_index = data.get("answer_index")

    if (
        isinstance(quiz_session_id, bool)
        or not isinstance(quiz_session_id, int)
        or quiz_session_id <= 0
    ):

        return jsonify({
            "success": False,
            "error": "Invalid quiz session."
        }), 400

    if not isinstance(question_id, str):

        return jsonify({
            "success": False,
            "error": "Invalid question identifier."
        }), 400

    if (
        isinstance(answer_index, bool)
        or not isinstance(answer_index, int)
    ):

        return jsonify({
            "success": False,
            "error": "A valid answer selection is required."
        }), 400

    question_index, question = find_question(question_id)

    if question is None:

        return jsonify({
            "success": False,
            "error": "Question not found."
        }), 404

    if (
        answer_index < 0
        or answer_index >= len(question["options"])
    ):

        return jsonify({
            "success": False,
            "error": "Invalid answer selection."
        }), 400

    learner_id = session["learner_id"]

    # Retrieve the session and confirm ownership.
    quiz = get_quiz_results(
        quiz_session_id,
        learner_id
    )

    if not quiz:

        return jsonify({
            "success": False,
            "error": "Quiz session not found."
        }), 404

    if quiz["status"] != "In Progress":

        return jsonify({
            "success": False,
            "error": "This quiz has already been completed."
        }), 400

    # Enforce the correct question order.
    expected_index = len(quiz["responses"])

    if expected_index >= len(QUIZ_QUESTIONS):

        return jsonify({
            "success": False,
            "error": "All questions have already been answered."
        }), 400

    if question_index != expected_index:

        return jsonify({
            "success": False,
            "error": "Please answer the questions in order."
        }), 400

    learner_answer = question["options"][answer_index]

    correct_answer = question["correct_answer"]

    is_correct = (
        answer_index == question["correct_index"]
    )

    try:

        save_quiz_response(
            session_id=quiz_session_id,
            learner_id=learner_id,
            module_name=MODULE_NAME,
            question_id=question_id,
            topic_name=question["topic"],
            question_text=question["question"],
            learner_answer=learner_answer,
            correct_answer=correct_answer,
            is_correct=is_correct
        )

    except ValueError as error:

        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    except Exception:

        app.logger.exception("Unable to save quiz response.")

        return jsonify({
            "success": False,
            "error": "Unable to record your answer. Please try again."
        }), 500

    # Prepare feedback.
    if is_correct:

        feedback = question["explanation"]

    else:

        feedback = (
            "Not quite. "
            + question["hint"]
            + " The correct answer is "
            + correct_answer
            + "."
        )

    answered_questions = expected_index + 1

    all_answered = (
        answered_questions == len(QUIZ_QUESTIONS)
    )

    return jsonify({
        "success": True,
        "is_correct": is_correct,
        "learner_answer": learner_answer,
        "correct_answer": correct_answer,
        "feedback": feedback,
        "answered_questions": answered_questions,
        "total_questions": len(QUIZ_QUESTIONS),
        "all_answered": all_answered,
        "next_question": (
            get_public_questions()[answered_questions]
            if not all_answered
            else None
        )
    })


# ==================================================
# COMPLETE QUIZ AND CALCULATE RESULTS
# ==================================================

@app.route("/api/quiz/complete", methods=["POST"])
@login_required
def finish_quiz():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({
            "success": False,
            "error": "A valid JSON request is required."
        }), 400

    quiz_session_id = data.get("session_id")

    if (
        isinstance(quiz_session_id, bool)
        or not isinstance(quiz_session_id, int)
        or quiz_session_id <= 0
    ):

        return jsonify({
            "success": False,
            "error": "Invalid quiz session."
        }), 400

    learner_id = session["learner_id"]

    try:

        # Finalise the quiz and calculate its score.
        results = complete_quiz_session(
            quiz_session_id,
            learner_id
        )

        # Update topic-specific mastery.
        for topic_result in results["topic_results"]:

            update_topic_mastery(
                learner_id=learner_id,
                module_name=MODULE_NAME,
                topic_name=topic_result["topic_name"]
            )

        return jsonify({
            "success": True,
            "results_url": url_for(
                "quiz_results_page",
                session_id=quiz_session_id
            ),
            "results": results
        })

    except ValueError as error:

        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    except Exception:

        app.logger.exception("Unable to complete quiz.")

        return jsonify({
            "success": False,
            "error": "Unable to complete the quiz. Please try again."
        }), 500


# ==================================================
# DEDICATED QUIZ RESULTS PAGE
# ==================================================

@app.route("/results/<int:session_id>")
@login_required
def quiz_results_page(session_id):

    results = get_quiz_results(
        session_id,
        session["learner_id"]
    )

    if not results:

        abort(404)

    if results["status"] != "Completed":

        return redirect(
            url_for("shapes_lesson")
        )

    return render_template(
        "results.html",
        username=session.get("username"),
        results=results
    )


# ==================================================
# QUIZ RESULTS API
# ==================================================

@app.route("/api/quiz/results/<int:session_id>")
@login_required
def quiz_results_api(session_id):

    results = get_quiz_results(
        session_id,
        session["learner_id"]
    )

    if not results:

        return jsonify({
            "success": False,
            "error": "Quiz results not found."
        }), 404

    return jsonify({
        "success": True,
        "results": results
    })


# ==================================================
# LEARNER QUIZ HISTORY
# ==================================================

@app.route("/api/quiz/history")
@login_required
def quiz_history():

    history = get_learner_quiz_history(
        session["learner_id"]
    )

    return jsonify({
        "quiz_history": history
    })


# ==================================================
# LEGACY SINGLE-ASSESSMENT SUBMISSION
# ==================================================

@app.route(
    "/api/assessments/submit",
    methods=["POST"]
)
@login_required
def submit_assessment():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({
            "success": False,
            "error": "A valid JSON request is required."
        }), 400

    shape = data.get("shape")
    answer_index = data.get("answer_index")

    legacy_questions = {

        "square": {
            "question": "How many equal sides does a square have?",
            "options": [
                "2 sides", "3 sides", "4 sides", "5 sides"
            ],
            "correct_index": 2
        },

        "rectangle": {
            "question": "Which sides of a rectangle are equal?",
            "options": [
                "All four sides",
                "Opposite sides",
                "Only one side",
                "No sides"
            ],
            "correct_index": 1
        },

        "triangle": {
            "question": "How many sides does a triangle have?",
            "options": [
                "2 sides", "3 sides", "4 sides", "5 sides"
            ],
            "correct_index": 1
        },

        "circle": {
            "question": "How many corners does a circle have?",
            "options": [
                "1 corner",
                "2 corners",
                "4 corners",
                "No corners"
            ],
            "correct_index": 3
        }
    }

    if shape not in legacy_questions:

        return jsonify({
            "success": False,
            "error": "Invalid assessment topic."
        }), 400

    if (
        isinstance(answer_index, bool)
        or not isinstance(answer_index, int)
    ):

        return jsonify({
            "success": False,
            "error": "Invalid answer selection."
        }), 400

    question = legacy_questions[shape]

    if (
        answer_index < 0
        or answer_index >= len(question["options"])
    ):

        return jsonify({
            "success": False,
            "error": "Invalid answer selection."
        }), 400

    learner_answer = question["options"][answer_index]

    is_correct = (
        answer_index == question["correct_index"]
    )

    correct_answer = question["options"][
        question["correct_index"]
    ]

    learner_id = session["learner_id"]

    save_assessment_attempt(
        learner_id=learner_id,
        module_name=MODULE_NAME,
        topic_name=shape.title(),
        question_text=question["question"],
        learner_answer=learner_answer,
        correct_answer=correct_answer,
        is_correct=is_correct
    )

    progress = update_topic_mastery(
        learner_id=learner_id,
        module_name=MODULE_NAME,
        topic_name=shape.title()
    )

    score = get_learner_score(learner_id)

    return jsonify({
        "success": True,
        "is_correct": is_correct,
        "correct_answer": correct_answer,
        "score": score,
        "progress": progress
    })


# ==================================================
# ASSESSMENT HISTORY
# ==================================================

@app.route("/api/assessments")
@login_required
def assessment_history():

    assessments = get_learner_assessments(
        session["learner_id"]
    )

    return jsonify({
        "assessments": assessments
    })


# ==================================================
# OVERALL LEARNER SCORE
# ==================================================

@app.route("/api/score")
@login_required
def learner_score():

    score = get_learner_score(
        session["learner_id"]
    )

    return jsonify(score)


# ==================================================
# IDENTIFY DIFFICULT TOPICS
# ==================================================

@app.route("/api/difficult-topics")
@login_required
def difficult_topics():

    topics = get_difficult_topics(
        session["learner_id"]
    )

    return jsonify({
        "difficult_topics": topics
    })


# ==================================================
# LEARNER PROGRESS
# ==================================================

@app.route("/api/progress")
@login_required
def learner_progress():

    progress = get_learner_progress(
        session["learner_id"]
    )

    return jsonify({
        "progress": progress
    })


# ==================================================
# LEARNER LOGOUT
# ==================================================

@app.route("/logout", methods=["POST"])
@login_required
def logout():

    session.clear()

    return redirect(
        url_for("login")
    )




# ==================================================
# MODULE 2: PERIMETER AND AREA
# MODULE 1 CONFIGURATION AND ROUTES ABOVE ARE RETAINED
# ==================================================

MODULE_2_NAME = "Understanding Perimeter and Area"

MODULE_2_QUESTIONS = [
    {
        "id": "pa_square_perimeter_1",
        "topic": "Square Perimeter",
        "question": "A square has a side length of 5 cm. What is its perimeter?",
        "options": ["10 cm", "15 cm", "20 cm", "25 cm"],
        "correct_index": 2,
        "correct_answer": "20 cm",
        "formula": "P = 4 × side",
        "working": "P = 4 × 5 = 20 cm",
        "explanation": "Correct! A square has four equal sides, so 4 × 5 = 20 cm.",
        "hint": "Multiply the side length by 4."
    },
    {
        "id": "pa_square_perimeter_2",
        "topic": "Square Perimeter",
        "question": "Each side of a square is 7 cm. Calculate its perimeter.",
        "options": ["14 cm", "21 cm", "28 cm", "49 cm"],
        "correct_index": 2,
        "correct_answer": "28 cm",
        "formula": "P = 4 × side",
        "working": "P = 4 × 7 = 28 cm",
        "explanation": "Correct! Four sides of 7 cm give 4 × 7 = 28 cm.",
        "hint": "A square has four equal sides. Calculate 4 × 7."
    },
    {
        "id": "pa_square_perimeter_3",
        "topic": "Square Perimeter",
        "question": "A square has a perimeter of 36 cm. How long is one side?",
        "options": ["6 cm", "8 cm", "9 cm", "12 cm"],
        "correct_index": 2,
        "correct_answer": "9 cm",
        "formula": "side = perimeter ÷ 4",
        "working": "side = 36 ÷ 4 = 9 cm",
        "explanation": "Correct! Divide the perimeter by 4 to find one equal side.",
        "hint": "Divide 36 cm by the four equal sides."
    },
    {
        "id": "pa_rectangle_perimeter_1",
        "topic": "Rectangle Perimeter",
        "question": "A rectangle is 8 cm long and 4 cm wide. What is its perimeter?",
        "options": ["12 cm", "20 cm", "24 cm", "32 cm"],
        "correct_index": 2,
        "correct_answer": "24 cm",
        "formula": "P = 2 × (length + width)",
        "working": "P = 2 × (8 + 4) = 2 × 12 = 24 cm",
        "explanation": "Correct! Add the length and width, then multiply the sum by 2.",
        "hint": "Add 8 and 4 first, then multiply the answer by 2."
    },
    {
        "id": "pa_rectangle_perimeter_2",
        "topic": "Rectangle Perimeter",
        "question": "A rectangle has a length of 10 cm and a width of 3 cm. Calculate its perimeter.",
        "options": ["13 cm", "20 cm", "26 cm", "30 cm"],
        "correct_index": 2,
        "correct_answer": "26 cm",
        "formula": "P = 2 × (length + width)",
        "working": "P = 2 × (10 + 3) = 2 × 13 = 26 cm",
        "explanation": "Correct! The perimeter is 26 cm.",
        "hint": "Calculate 2 × (10 + 3)."
    },
    {
        "id": "pa_rectangle_perimeter_3",
        "topic": "Rectangle Perimeter",
        "question": "A rectangle has a perimeter of 30 cm and a width of 5 cm. What is its length?",
        "options": ["5 cm", "8 cm", "10 cm", "15 cm"],
        "correct_index": 2,
        "correct_answer": "10 cm",
        "formula": "length = (perimeter ÷ 2) − width",
        "working": "length = (30 ÷ 2) − 5 = 15 − 5 = 10 cm",
        "explanation": "Correct! Half the perimeter is 15 cm. Subtract the 5 cm width to get 10 cm.",
        "hint": "Divide 30 by 2, then subtract 5."
    },
    {
        "id": "pa_square_area_1",
        "topic": "Square Area",
        "question": "A square has a side length of 5 cm. What is its area?",
        "options": ["10 cm²", "20 cm²", "25 cm²", "30 cm²"],
        "correct_index": 2,
        "correct_answer": "25 cm²",
        "formula": "A = side × side",
        "working": "A = 5 × 5 = 25 cm²",
        "explanation": "Correct! Multiply the side by itself: 5 × 5 = 25 cm².",
        "hint": "For the area of a square, multiply the side length by itself."
    },
    {
        "id": "pa_square_area_2",
        "topic": "Square Area",
        "question": "Each side of a square is 6 cm. Calculate its area.",
        "options": ["12 cm²", "24 cm²", "36 cm²", "48 cm²"],
        "correct_index": 2,
        "correct_answer": "36 cm²",
        "formula": "A = side × side",
        "working": "A = 6 × 6 = 36 cm²",
        "explanation": "Correct! The area is 36 square centimetres.",
        "hint": "Multiply 6 by 6."
    },
    {
        "id": "pa_square_area_3",
        "topic": "Square Area",
        "question": "A square has an area of 49 cm². What is the length of one side?",
        "options": ["6 cm", "7 cm", "8 cm", "9 cm"],
        "correct_index": 1,
        "correct_answer": "7 cm",
        "formula": "side × side = area",
        "working": "7 × 7 = 49 cm², so the side is 7 cm.",
        "explanation": "Correct! Seven multiplied by seven equals 49.",
        "hint": "Find the number that multiplied by itself gives 49."
    },
    {
        "id": "pa_rectangle_area_1",
        "topic": "Rectangle Area",
        "question": "A rectangle is 8 cm long and 4 cm wide. What is its area?",
        "options": ["12 cm²", "24 cm²", "32 cm²", "36 cm²"],
        "correct_index": 2,
        "correct_answer": "32 cm²",
        "formula": "A = length × width",
        "working": "A = 8 × 4 = 32 cm²",
        "explanation": "Correct! Multiply the length by the width: 8 × 4 = 32 cm².",
        "hint": "Multiply 8 cm by 4 cm."
    },
    {
        "id": "pa_rectangle_area_2",
        "topic": "Rectangle Area",
        "question": "A rectangle has a length of 9 cm and a width of 3 cm. Calculate its area.",
        "options": ["12 cm²", "18 cm²", "27 cm²", "36 cm²"],
        "correct_index": 2,
        "correct_answer": "27 cm²",
        "formula": "A = length × width",
        "working": "A = 9 × 3 = 27 cm²",
        "explanation": "Correct! The area is 27 square centimetres.",
        "hint": "Multiply the length, 9, by the width, 3."
    },
    {
        "id": "pa_rectangle_area_3",
        "topic": "Rectangle Area",
        "question": "A rectangle has an area of 40 cm² and a width of 5 cm. What is its length?",
        "options": ["5 cm", "6 cm", "8 cm", "10 cm"],
        "correct_index": 2,
        "correct_answer": "8 cm",
        "formula": "length = area ÷ width",
        "working": "length = 40 ÷ 5 = 8 cm",
        "explanation": "Correct! Divide the area by the width to find the length.",
        "hint": "Divide 40 cm² by 5 cm."
    }
]


def get_module2_public_questions():
    """Return Module 2 questions without exposing answer keys."""
    return [
        {
            "id": question["id"],
            "topic": question["topic"],
            "question": question["question"],
            "options": question["options"],
            "formula": question["formula"]
        }
        for question in MODULE_2_QUESTIONS
    ]


def find_module2_question(question_id):
    for index, question in enumerate(MODULE_2_QUESTIONS):
        if question["id"] == question_id:
            return index, question
    return None, None


@app.route("/perimeter-area")
@login_required
def perimeter_area_lesson():
    return render_template(
        "perimeter_area.html",
        username=session.get("username")
    )


@app.route("/api/module2/quiz/start", methods=["POST"])
@login_required
def start_module2_quiz():
    try:
        session_id = create_quiz_session(
            learner_id=session["learner_id"],
            module_name=MODULE_2_NAME,
            total_questions=len(MODULE_2_QUESTIONS)
        )

        return jsonify({
            "success": True,
            "session_id": session_id,
            "module_name": MODULE_2_NAME,
            "total_questions": len(MODULE_2_QUESTIONS),
            "questions": get_module2_public_questions()
        })

    except Exception:
        app.logger.exception("Unable to start Module 2 quiz.")
        return jsonify({
            "success": False,
            "error": "Unable to start the perimeter and area assessment."
        }), 500


@app.route("/api/module2/quiz/answer", methods=["POST"])
@login_required
def submit_module2_answer():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "error": "A valid JSON request is required."
        }), 400

    session_id = data.get("session_id")
    question_id = data.get("question_id")
    answer_index = data.get("answer_index")

    if (
        isinstance(session_id, bool)
        or not isinstance(session_id, int)
        or session_id <= 0
    ):
        return jsonify({
            "success": False,
            "error": "Invalid quiz session."
        }), 400

    if not isinstance(question_id, str):
        return jsonify({
            "success": False,
            "error": "Invalid question identifier."
        }), 400

    if (
        isinstance(answer_index, bool)
        or not isinstance(answer_index, int)
    ):
        return jsonify({
            "success": False,
            "error": "Please select a valid answer."
        }), 400

    question_index, question = find_module2_question(question_id)

    if question is None:
        return jsonify({
            "success": False,
            "error": "Question not found."
        }), 404

    if answer_index < 0 or answer_index >= len(question["options"]):
        return jsonify({
            "success": False,
            "error": "Invalid answer selection."
        }), 400

    learner_id = session["learner_id"]
    quiz = get_quiz_results(session_id, learner_id)

    if not quiz or quiz["module_name"] != MODULE_2_NAME:
        return jsonify({
            "success": False,
            "error": "Module 2 quiz session not found."
        }), 404

    if quiz["status"] != "In Progress":
        return jsonify({
            "success": False,
            "error": "This assessment has already been completed."
        }), 400

    expected_index = len(quiz["responses"])

    if expected_index >= len(MODULE_2_QUESTIONS):
        return jsonify({
            "success": False,
            "error": "All questions have already been answered."
        }), 400

    if question_index != expected_index:
        return jsonify({
            "success": False,
            "error": "Please answer the questions in order."
        }), 400

    learner_answer = question["options"][answer_index]
    correct_answer = question["correct_answer"]
    is_correct = answer_index == question["correct_index"]

    try:
        save_quiz_response(
            session_id=session_id,
            learner_id=learner_id,
            module_name=MODULE_2_NAME,
            question_id=question_id,
            topic_name=question["topic"],
            question_text=question["question"],
            learner_answer=learner_answer,
            correct_answer=correct_answer,
            is_correct=is_correct
        )

    except ValueError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    except Exception:
        app.logger.exception("Unable to save Module 2 answer.")
        return jsonify({
            "success": False,
            "error": "Unable to record your answer."
        }), 500

    feedback = (
        question["explanation"]
        if is_correct
        else (
            "Not quite. "
            + question["hint"]
            + " The correct answer is "
            + correct_answer
            + "."
        )
    )

    answered_questions = expected_index + 1
    all_answered = answered_questions == len(MODULE_2_QUESTIONS)

    return jsonify({
        "success": True,
        "is_correct": is_correct,
        "learner_answer": learner_answer,
        "correct_answer": correct_answer,
        "feedback": feedback,
        "formula": question["formula"],
        "working": question["working"],
        "answered_questions": answered_questions,
        "total_questions": len(MODULE_2_QUESTIONS),
        "all_answered": all_answered,
        "next_question": (
            get_module2_public_questions()[answered_questions]
            if not all_answered
            else None
        )
    })


@app.route("/api/module2/quiz/complete", methods=["POST"])
@login_required
def complete_module2_quiz():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "error": "A valid JSON request is required."
        }), 400

    session_id = data.get("session_id")

    if (
        isinstance(session_id, bool)
        or not isinstance(session_id, int)
        or session_id <= 0
    ):
        return jsonify({
            "success": False,
            "error": "Invalid quiz session."
        }), 400

    learner_id = session["learner_id"]

    try:
        existing = get_quiz_results(session_id, learner_id)

        if not existing or existing["module_name"] != MODULE_2_NAME:
            return jsonify({
                "success": False,
                "error": "Module 2 quiz session not found."
            }), 404

        results = complete_quiz_session(session_id, learner_id)

        for topic_result in results["topic_results"]:
            update_topic_mastery(
                learner_id=learner_id,
                module_name=MODULE_2_NAME,
                topic_name=topic_result["topic_name"]
            )

        return jsonify({
            "success": True,
            "results_url": url_for(
                "quiz_results_page",
                session_id=session_id
            ),
            "results": results
        })

    except ValueError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    except Exception:
        app.logger.exception("Unable to complete Module 2 quiz.")
        return jsonify({
            "success": False,
            "error": "Unable to complete the assessment."
        }), 500




@app.route("/api/module2/quiz/questions")
@login_required
def module2_quiz_questions():
    """Return Module 2 questions without exposing answer keys."""
    return jsonify({
        "success": True,
        "questions": get_module2_public_questions()
    })


# ==================================================
# APPLICATION HEALTH CHECK
# ==================================================

@app.route("/api/health")
def health_check():

    return jsonify({
        "status": "success",
        "application": "Learn Geometry",
        "message": "Application is running successfully."
    })


# ==================================================
# ONTOLOGY: SHAPES
# ==================================================

@app.route("/api/shapes")
def shapes_api():

    return jsonify({
        "shapes": get_shapes(ontology)
    })


# ==================================================
# ONTOLOGY: LEARNING MODULES
# ==================================================

@app.route("/api/modules")
def modules_api():

    return jsonify({
        "modules": get_learning_modules(ontology)
    })


# ==================================================
# ONTOLOGY: GEOMETRIC FORMULAS
# ==================================================

@app.route("/api/formulas")
def formulas_api():

    return jsonify({
        "formulas": get_formulas(ontology)
    })


# ==================================================
# APPLICATION STARTUP
# ==================================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
