import sqlite3

DB_NAME = "biolearn.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            department TEXT,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic_id INTEGER,
            title TEXT,
            content TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pdf_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic_id INTEGER,
            title TEXT NOT NULL,
            file_path TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS videos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic_id INTEGER,
            title TEXT,
            url TEXT,
            description TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quiz_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic_id INTEGER,
            question TEXT,
            option1 TEXT,
            option2 TEXT,
            option3 TEXT,
            option4 TEXT,
            correct_answer TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic_id INTEGER,
            title TEXT,
            total_marks TEXT,
            duration TEXT,
            description TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quiz_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name TEXT NOT NULL,
            topic_title TEXT NOT NULL,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            percentage REAL NOT NULL
        )
    """)

    conn.commit()

    cursor.execute("SELECT COUNT(*) AS count FROM users")
    user_count = cursor.fetchone()["count"]

    if user_count == 0:
        cursor.execute("""
            INSERT INTO users (name, email, department, password, role)
            VALUES
            ('Admin User', 'admin@biolearn.com', 'Administration', 'admin123', 'admin'),
            ('Student User', 'student@biolearn.com', 'Biotechnology', 'student123', 'student')
        """)

    cursor.execute("SELECT COUNT(*) AS count FROM topics")
    topic_count = cursor.fetchone()["count"]

    if topic_count == 0:
        cursor.execute("""
            INSERT INTO topics (title, description)
            VALUES
            ('Gene Regulation', 'Learn about gene control mechanisms and expression.'),
            ('Metabolic Pathways', 'Understand biochemical pathways and energy production.'),
            ('Cell Biology', 'Study the structure and function of cells.'),
            ('Genetics', 'Learn heredity, genes and inheritance patterns.')
        """)

        cursor.execute("""
            INSERT INTO notes (topic_id, title, content)
            VALUES
            (1, 'Gene Regulation Notes', 'Gene regulation controls how genes are switched on and off in cells.'),
            (2, 'Metabolic Pathways Notes', 'Metabolic pathways describe chemical reactions involved in maintaining life.'),
            (3, 'Cell Biology Notes', 'Cells are the basic structural and functional units of life.'),
            (4, 'Genetics Notes', 'Genetics is the study of genes, heredity, and variation in living organisms.')
        """)

        cursor.execute("""
            INSERT INTO videos (topic_id, title, url, description)
            VALUES
            (1, 'Gene Regulation Video', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ', 'Introduction to gene regulation'),
            (2, 'Metabolic Pathways Video', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ', 'Basics of metabolic pathways'),
            (3, 'Cell Biology Video', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ', 'Cell biology fundamentals'),
            (4, 'Genetics Video', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ', 'Genetics introduction')
        """)

        cursor.execute("""
            INSERT INTO quiz_questions (topic_id, question, option1, option2, option3, option4, correct_answer)
            VALUES
            (1, 'Which molecule carries genetic information?', 'ATP', 'DNA', 'Protein', 'Glucose', 'DNA'),
            (2, 'Which process produces ATP in cells?', 'Photosynthesis', 'Respiration', 'Digestion', 'Diffusion', 'Respiration')
        """)

        cursor.execute("""
            INSERT INTO assessments (topic_id, title, total_marks, duration, description)
            VALUES
            (1, 'Gene Regulation Test', '25', '30 Minutes', 'Assessment on gene structure, expression and regulation.'),
            (2, 'Metabolic Pathways Test', '20', '25 Minutes', 'Assessment on enzymes, ATP and metabolic cycles.')
        """)
        cursor.execute("""
    CREATE TABLE IF NOT EXISTS assessment_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name TEXT NOT NULL,
        topic_title TEXT NOT NULL,
        score INTEGER NOT NULL,
        total INTEGER NOT NULL,
        percentage REAL NOT NULL
    )
""")

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")