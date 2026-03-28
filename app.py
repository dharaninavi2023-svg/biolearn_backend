import os
import re
import PyPDF2
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
from database import init_db, get_connection

app = Flask(__name__)
CORS(app)

init_db()

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


# ================= HELPERS =================

def extract_text_from_pdf(file_path):
    text = ""
    with open(file_path, "rb") as file:
        reader = PyPDF2.PdfReader(file)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text


def parse_quiz(text):
    questions = []

    pattern = r"""
        \d+\)\s*(.*?)\s*
        A\)\s*(.*?)\s*
        B\)\s*(.*?)\s*
        C\)\s*(.*?)\s*
        D\)\s*(.*?)\s*
        Answer:\s*([A-D])
    """

    matches = re.findall(pattern, text, re.DOTALL | re.VERBOSE)

    for match in matches:
        question = match[0].strip()
        option1 = match[1].strip()
        option2 = match[2].strip()
        option3 = match[3].strip()
        option4 = match[4].strip()
        answer_letter = match[5].strip().upper()

        if answer_letter == "A":
            correct_answer = option1
        elif answer_letter == "B":
            correct_answer = option2
        elif answer_letter == "C":
            correct_answer = option3
        elif answer_letter == "D":
            correct_answer = option4
        else:
            correct_answer = ""

        questions.append({
            "question": question,
            "option1": option1,
            "option2": option2,
            "option3": option3,
            "option4": option4,
            "correct_answer": correct_answer
        })

    return questions


def make_public_file_url(file_name):
    base_url = request.host_url.rstrip("/")
    return f"{base_url}/uploads/{file_name}"


# ================= HOME =================

@app.route("/")
def home():
    return jsonify({
        "message": "BIOLEARN AI backend running successfully"
    })


# ================= AUTH =================

@app.route("/register", methods=["POST"])
def register():
    data = request.get_json() or {}

    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    department = (data.get("department") or "").strip()
    password = (data.get("password") or "").strip()

    if not name or not email or not department or not password:
        return jsonify({
            "success": False,
            "message": "All fields are required"
        }), 400

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
    existing_user = cursor.fetchone()

    if existing_user:
        conn.close()
        return jsonify({
            "success": False,
            "message": "Email already exists"
        }), 400

    cursor.execute(
        "INSERT INTO users (name, email, department, password, role) VALUES (?, ?, ?, ?, ?)",
        (name, email, department, password, "student")
    )

    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Account created successfully"
    })


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}

    email = (data.get("email") or "").strip().lower()
    password = (data.get("password") or "").strip()

    if not email or not password:
        return jsonify({
            "success": False,
            "message": "Email and password are required"
        }), 400

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE email = ? AND password = ?",
        (email, password)
    )
    user = cursor.fetchone()
    conn.close()

    if user:
        return jsonify({
            "success": True,
            "message": "Login successful",
            "user": {
                "id": user["id"],
                "name": user["name"],
                "email": user["email"],
                "department": user["department"],
                "role": user["role"]
            }
        })

    return jsonify({
        "success": False,
        "message": "Invalid email or password"
    }), 401


@app.route("/all-users", methods=["GET"])
def all_users():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, email, department, role FROM users")
    users = cursor.fetchall()
    conn.close()

    return jsonify([
        {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "department": user["department"],
            "role": user["role"]
        }
        for user in users
    ])


# ================= TOPICS =================

@app.route("/topics", methods=["GET"])
def get_topics():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM topics")
    topics = cursor.fetchall()
    conn.close()

    return jsonify([
        {
            "id": topic["id"],
            "title": topic["title"],
            "description": topic["description"]
        }
        for topic in topics
    ])


@app.route("/add-topic", methods=["POST"])
def add_topic():
    data = request.get_json() or {}

    title = (data.get("title") or "").strip()
    description = (data.get("description") or "").strip()

    if not title or not description:
        return jsonify({
            "success": False,
            "message": "Title and description are required"
        }), 400

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO topics (title, description) VALUES (?, ?)",
        (title, description)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Topic added successfully"
    })


@app.route("/delete-topic/<int:id>", methods=["DELETE"])
def delete_topic(id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM topics WHERE id = ?", (id,))
    topic = cursor.fetchone()

    if not topic:
        conn.close()
        return jsonify({
            "success": False,
            "message": "Topic not found"
        }), 404

    cursor.execute("DELETE FROM topics WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Topic deleted successfully"
    })


# ================= TEXT NOTES =================

@app.route("/notes/<int:topic_id>", methods=["GET"])
def get_notes(topic_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM notes WHERE topic_id = ?", (topic_id,))
    notes = cursor.fetchall()
    conn.close()

    return jsonify([
        {
            "id": note["id"],
            "topic_id": note["topic_id"],
            "title": note["title"],
            "content": note["content"]
        }
        for note in notes
    ])


@app.route("/add-notes", methods=["POST"])
def add_notes():
    data = request.get_json() or {}

    topic_id = data.get("topic_id")
    title = (data.get("title") or "").strip()
    content = (data.get("content") or "").strip()

    if not topic_id or not title or not content:
        return jsonify({
            "success": False,
            "message": "All fields are required"
        }), 400

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO notes (topic_id, title, content) VALUES (?, ?, ?)",
        (topic_id, title, content)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Notes added successfully"
    })


# ================= PDF NOTES =================

@app.route("/upload_notes", methods=["POST"])
def upload_notes():
    topic_id = (request.form.get("topic_id") or "").strip()
    title = (request.form.get("title") or "").strip()

    if not topic_id or not title:
        return jsonify({
            "success": False,
            "message": "Topic ID and title are required"
        }), 400

    if "file" not in request.files:
        return jsonify({
            "success": False,
            "message": "No file uploaded"
        }), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({
            "success": False,
            "message": "No filename selected"
        }), 400

    filename = secure_filename(file.filename)

    if not filename.lower().endswith(".pdf"):
        return jsonify({
            "success": False,
            "message": "Only PDF files are allowed"
        }), 400

    unique_filename = filename
    save_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_filename)

    base_name, ext = os.path.splitext(filename)
    counter = 1
    while os.path.exists(save_path):
        unique_filename = f"{base_name}_{counter}{ext}"
        save_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_filename)
        counter += 1

    file.save(save_path)

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO pdf_notes (topic_id, title, file_path) VALUES (?, ?, ?)",
        (topic_id, title, unique_filename)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "PDF uploaded successfully"
    })


@app.route("/pdf-notes/<int:topic_id>", methods=["GET"])
def get_pdf_notes(topic_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM pdf_notes WHERE topic_id = ?", (topic_id,))
    pdf_notes = cursor.fetchall()
    conn.close()

    return jsonify([
        {
            "id": note["id"],
            "topic_id": note["topic_id"],
            "title": note["title"],
            "file_path": note["file_path"],
            "file_url": make_public_file_url(note["file_path"])
        }
        for note in pdf_notes
    ])


@app.route("/delete_pdf/<int:id>", methods=["DELETE"])
def delete_pdf(id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT file_path FROM pdf_notes WHERE id = ?", (id,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        return jsonify({
            "success": False,
            "message": "PDF not found"
        }), 404

    file_name = row["file_path"]
    file_path = os.path.join(app.config["UPLOAD_FOLDER"], file_name)

    if os.path.exists(file_path):
        os.remove(file_path)

    cursor.execute("DELETE FROM pdf_notes WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "PDF deleted successfully"
    })


@app.route("/uploads/<path:filename>", methods=["GET"])
def serve_uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


# ================= VIDEOS =================

@app.route("/videos/<int:topic_id>", methods=["GET"])
def get_videos(topic_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM videos WHERE topic_id = ?", (topic_id,))
    videos = cursor.fetchall()
    conn.close()

    return jsonify([
        {
            "id": video["id"],
            "topic_id": video["topic_id"],
            "title": video["title"],
            "url": video["url"],
            "description": video["description"]
        }
        for video in videos
    ])


@app.route("/add-video", methods=["POST"])
def add_video():
    data = request.get_json() or {}

    topic_id = data.get("topic_id")
    title = (data.get("title") or "").strip()
    url = (data.get("url") or "").strip()
    description = (data.get("description") or "").strip()

    if not topic_id or not title or not url or not description:
        return jsonify({
            "success": False,
            "message": "All fields are required"
        }), 400

    if not url.startswith("http://") and not url.startswith("https://"):
        url = "https://" + url

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO videos (topic_id, title, url, description) VALUES (?, ?, ?, ?)",
        (topic_id, title, url, description)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Video added successfully"
    })


@app.route("/delete_video/<int:id>", methods=["DELETE"])
def delete_video(id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM videos WHERE id = ?", (id,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        return jsonify({
            "success": False,
            "message": "Video not found"
        }), 404

    cursor.execute("DELETE FROM videos WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Video deleted successfully"
    })


# ================= QUIZ =================

@app.route("/quiz/<int:topic_id>", methods=["GET"])
def get_quiz(topic_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM quiz_questions WHERE topic_id = ?",
        (topic_id,)
    )
    questions = cursor.fetchall()
    conn.close()

    return jsonify([
        {
            "id": q["id"],
            "topic_id": q["topic_id"],
            "question": q["question"],
            "option1": q["option1"],
            "option2": q["option2"],
            "option3": q["option3"],
            "option4": q["option4"],
            "correct_answer": q["correct_answer"]
        }
        for q in questions
    ])


@app.route("/add-quiz", methods=["POST"])
def add_quiz():
    data = request.get_json() or {}

    topic_id = data.get("topic_id")
    question = (data.get("question") or "").strip()
    option1 = (data.get("option1") or "").strip()
    option2 = (data.get("option2") or "").strip()
    option3 = (data.get("option3") or "").strip()
    option4 = (data.get("option4") or "").strip()
    correct_answer = (data.get("correct_answer") or "").strip()

    if not topic_id or not question or not option1 or not option2 or not option3 or not option4 or not correct_answer:
        return jsonify({
            "success": False,
            "message": "All fields are required"
        }), 400

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO quiz_questions
        (topic_id, question, option1, option2, option3, option4, correct_answer)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (topic_id, question, option1, option2, option3, option4, correct_answer)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Quiz question added successfully"
    })


@app.route("/generate-quiz-from-pdf/<int:topic_id>", methods=["POST"])
def generate_quiz_from_pdf(topic_id):
    if "file" not in request.files:
        return jsonify({
            "success": False,
            "message": "No PDF uploaded"
        }), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({
            "success": False,
            "message": "No file selected"
        }), 400

    filename = secure_filename(file.filename)

    if not filename.lower().endswith(".pdf"):
        return jsonify({
            "success": False,
            "message": "Only PDF files are allowed"
        }), 400

    unique_filename = filename
    save_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_filename)

    base_name, ext = os.path.splitext(filename)
    counter = 1
    while os.path.exists(save_path):
        unique_filename = f"{base_name}_{counter}{ext}"
        save_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_filename)
        counter += 1

    file.save(save_path)

    text = extract_text_from_pdf(save_path)
    questions = parse_quiz(text)

    if not questions:
        return jsonify({
            "success": False,
            "message": "No valid quiz format found in PDF"
        }), 400

    conn = get_connection()
    cursor = conn.cursor()

    added_count = 0
    for q in questions:
        cursor.execute(
            """
            INSERT INTO quiz_questions
            (topic_id, question, option1, option2, option3, option4, correct_answer)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                topic_id,
                q["question"],
                q["option1"],
                q["option2"],
                q["option3"],
                q["option4"],
                q["correct_answer"]
            )
        )
        added_count += 1

    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": f"{added_count} questions added successfully"
    })


# ================= QUIZ RESULTS =================

@app.route("/save-quiz-result", methods=["POST"])
def save_quiz_result():
    data = request.get_json() or {}

    user_name = (data.get("user_name") or "").strip()
    topic_title = (data.get("topic_title") or "").strip()
    score = data.get("score")
    total = data.get("total")
    percentage = data.get("percentage")

    if not user_name or not topic_title or score is None or total is None or percentage is None:
        return jsonify({
            "success": False,
            "message": "All fields are required"
        }), 400

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO quiz_results (user_name, topic_title, score, total, percentage)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_name, topic_title, score, total, percentage)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Quiz result saved successfully"
    })


@app.route("/quiz-results", methods=["GET"])
def get_quiz_results():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM quiz_results ORDER BY id DESC")
    results = cursor.fetchall()
    conn.close()

    return jsonify([
        {
            "id": row["id"],
            "user_name": row["user_name"],
            "topic_title": row["topic_title"],
            "score": row["score"],
            "total": row["total"],
            "percentage": row["percentage"]
        }
        for row in results
    ])


# ================= ASSESSMENTS =================

@app.route("/assessment/<int:topic_id>", methods=["GET"])
def get_assessment(topic_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM assessments WHERE topic_id = ?",
        (topic_id,)
    )
    assessments = cursor.fetchall()
    conn.close()

    return jsonify([
        {
            "id": a["id"],
            "topic_id": a["topic_id"],
            "title": a["title"],
            "total_marks": a["total_marks"],
            "duration": a["duration"],
            "description": a["description"]
        }
        for a in assessments
    ])


@app.route("/add-assessment", methods=["POST"])
def add_assessment():
    data = request.get_json() or {}

    topic_id = data.get("topic_id")
    title = (data.get("title") or "").strip()
    total_marks = (data.get("total_marks") or "").strip()
    duration = (data.get("duration") or "").strip()
    description = (data.get("description") or "").strip()

    if not topic_id or not title or not total_marks or not duration or not description:
        return jsonify({
            "success": False,
            "message": "All fields are required"
        }), 400

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO assessments
        (topic_id, title, total_marks, duration, description)
        VALUES (?, ?, ?, ?, ?)
        """,
        (topic_id, title, total_marks, duration, description)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Assessment added successfully"
    })


# ================= ASSESSMENT RESULTS =================

@app.route("/save-assessment-result", methods=["POST"])
def save_assessment_result():
    data = request.get_json() or {}

    user_name = (data.get("user_name") or "").strip()
    topic_title = (data.get("topic_title") or "").strip()
    score = data.get("score")
    total = data.get("total")
    percentage = data.get("percentage")

    if not user_name or not topic_title or score is None or total is None or percentage is None:
        return jsonify({
            "success": False,
            "message": "All fields are required"
        }), 400

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO assessment_results (user_name, topic_title, score, total, percentage)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_name, topic_title, score, total, percentage)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Assessment result saved successfully"
    })


@app.route("/assessment-results", methods=["GET"])
def get_assessment_results():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM assessment_results ORDER BY id DESC")
    results = cursor.fetchall()
    conn.close()

    return jsonify([
        {
            "id": row["id"],
            "user_name": row["user_name"],
            "topic_title": row["topic_title"],
            "score": row["score"],
            "total": row["total"],
            "percentage": row["percentage"]
        }
        for row in results
    ])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)