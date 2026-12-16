
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import date, datetime
import sqlite3
import os


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)

app = Flask(
    __name__,
    template_folder=os.path.join(PROJECT_DIR, "frontend", "templates"),
    static_folder=os.path.join(PROJECT_DIR, "frontend", "static")
)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "temporary-development-key"
)

DATABASE = os.path.join(BASE_DIR, "database.db")


def get_db_connection():

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def owner_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("login"))

        if session.get("role") != "owner":
            return "Access Denied: Admin privileges required.", 403

        return function(*args, **kwargs)

    return wrapper


def api_owner_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            return jsonify({
                "error": "Please log in first."
            }), 401

        if session.get("role") != "owner":
            return jsonify({
                "error": "Admin privileges required."
            }), 403

        return function(*args, **kwargs)

    return wrapper


def create_users_table():

    connection = get_db_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()

    print("Users table created successfully!")



def create_table():

    connection = get_db_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            subject TEXT NOT NULL,
            date TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()

    print("Books table created successfully!")


def create_borrowed_books_table():

    connection = get_db_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS borrowed_books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            book_id INTEGER NOT NULL,
            borrow_date TEXT NOT NULL,
            return_date TEXT,
            status TEXT NOT NULL DEFAULT 'Borrowed',

            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (book_id) REFERENCES books(id)
        )
    """)

    connection.commit()
    connection.close()

    print("Borrowed books table created successfully!")



def create_owner_account():

    connection = get_db_connection()

    owner = connection.execute("""
        SELECT id FROM users
        WHERE role = 'owner'
    """).fetchone()

    if owner is None:

        username = "admin"
        password = "admin123"

        hashed_password = generate_password_hash(password)

        try:

            connection.execute("""
                INSERT INTO users (username, password, role)
                VALUES (?, ?, ?)
            """, (username, hashed_password, "owner"))

            connection.commit()

            print("Default owner account created!")

        except sqlite3.IntegrityError:

            print("The username 'admin' already exists.")

    else:

        print("Owner account already exists!")

    connection.close()


@app.route("/")
def home():

    connection = get_db_connection()

    books = connection.execute("""
        SELECT * FROM books
        ORDER BY id DESC
    """).fetchall()

    connection.close()

    return render_template("index.html", books=books)



@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        # Check empty fields
        if not username or not password or not confirm_password:
            flash("Please fill in all fields.", "error")
            return redirect(url_for("register"))

        # Check if passwords match
        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("register"))

        # Check password length
        if len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
            return redirect(url_for("register"))

        connection = get_db_connection()

        # Check for existing username
        existing_user = connection.execute("""
            SELECT id FROM users
            WHERE username = ?
        """, (username,)).fetchone()

        if existing_user:

            connection.close()

            flash("Username already exists.", "error")
            return redirect(url_for("register"))

        # Hash password before saving
        hashed_password = generate_password_hash(password)

        try:

            connection.execute("""
                INSERT INTO users (username, password, role)
                VALUES (?, ?, ?)
            """, (username, hashed_password, "user"))

            connection.commit()

        except sqlite3.IntegrityError:

            connection.close()

            flash("Username already exists.", "error")
            return redirect(url_for("register"))

        connection.close()

        flash("Registration successful! You can now log in.", "success")

        return redirect(url_for("login"))

    return render_template("register.html")



@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:

            flash("Please enter your username and password.", "error")
            return redirect(url_for("login"))

        connection = get_db_connection()

        user = connection.execute("""
            SELECT * FROM users
            WHERE username = ?
        """, (username,)).fetchone()

        connection.close()

        if user and check_password_hash(user["password"], password):

            session.clear()

            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]

            flash("Login successful!", "success")

            if user["role"] == "owner":
                return redirect(url_for("admin"))

            return redirect(url_for("user_dashboard"))

        flash("Invalid username or password.", "error")

        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/admin")
@owner_required
def admin():

    connection = get_db_connection()

    books = connection.execute("""
        SELECT * FROM books
        ORDER BY id DESC
    """).fetchall()

    connection.close()

    return render_template("admin.html", books=books)


@app.route("/api/dashboard", methods=["GET"])
@api_owner_required
def dashboard_stats():

    connection = get_db_connection()

    total_books = connection.execute("""
        SELECT COUNT(*) AS total
        FROM books
    """).fetchone()["total"]

    total_users = connection.execute("""
        SELECT COUNT(*) AS total
        FROM users
        WHERE role = 'user'
    """).fetchone()["total"]

    total_borrowed = connection.execute("""
        SELECT COUNT(*) AS total
        FROM borrowed_books
        WHERE status = 'Borrowed'
    """).fetchone()["total"]

    connection.close()

    return jsonify({
        "total_books": total_books,
        "total_users": total_users,
        "total_borrowed": total_borrowed
    })



@app.route("/api/books", methods=["GET"])
def get_books():

    connection = get_db_connection()

    books = connection.execute("""
        SELECT * FROM books
        ORDER BY id DESC
    """).fetchall()

    connection.close()

    return jsonify([dict(book) for book in books])


@app.route("/api/books", methods=["POST"])
@api_owner_required
def add_book():

    data = request.get_json(silent=True) or {}

    title = data.get("title", "").strip()
    author = data.get("author", "").strip()

    subject = data.get("subject", data.get("genre", "")).strip()

    book_date = data.get("date", "").strip()

    if not title or not author or not subject or not book_date:

        return jsonify({
            "error": "Please provide all book information."
        }), 400

    connection = get_db_connection()

    connection.execute("""
        INSERT INTO books (title, author, subject, date)
        VALUES (?, ?, ?, ?)
    """, (title, author, subject, book_date))

    connection.commit()
    connection.close()

    return jsonify({
        "message": "Book added successfully!"
    }), 201



@app.route("/api/books/<int:book_id>", methods=["PUT"])
@api_owner_required
def update_book(book_id):

    data = request.get_json(silent=True) or {}

    title = data.get("title", "").strip()
    author = data.get("author", "").strip()

    subject = data.get("subject", data.get("genre", "")).strip()

    book_date = data.get("date", "").strip()

    if not title or not author or not subject or not book_date:

        return jsonify({
            "error": "Please provide all book information."
        }), 400

    connection = get_db_connection()

    book = connection.execute("""
        SELECT id FROM books
        WHERE id = ?
    """, (book_id,)).fetchone()

    if book is None:

        connection.close()

        return jsonify({
            "error": "Book not found."
        }), 404

    book_date = data.get("date", "").strip()

    try:
        datetime.strptime(book_date, "%Y-%m-%d")

    except ValueError:
        return jsonify({
            "error": "Invalid date! Please use YYYY-MM-DD."
        }), 400
    connection.execute("""
        UPDATE books
        SET title = ?, author = ?, subject = ?, date = ?
        WHERE id = ?
    """, (title, author, subject, book_date, book_id))

    connection.commit()
    connection.close()

    return jsonify({
        "message": "Book updated successfully!"
    })



@app.route("/api/books/<int:book_id>", methods=["DELETE"])
@api_owner_required
def delete_book(book_id):

    connection = get_db_connection()

    book = connection.execute("""
        SELECT id FROM books
        WHERE id = ?
    """, (book_id,)).fetchone()

    if book is None:

        connection.close()

        return jsonify({
            "error": "Book not found."
        }), 404

    borrowed = connection.execute("""
        SELECT id FROM borrowed_books
        WHERE book_id = ?
    """, (book_id,)).fetchone()

    if borrowed:

        connection.close()

        return jsonify({
            "error": "This book has borrowing history and cannot be deleted."
        }), 400

    connection.execute("""
        DELETE FROM books
        WHERE id = ?
    """, (book_id,))

    connection.commit()
    connection.close()

    return jsonify({
        "message": "Book deleted successfully!"
    })


@app.route("/borrow/<int:book_id>", methods=["POST"])
def borrow_book(book_id):

    if "user_id" not in session:

        flash("Please log in to borrow a book.", "error")
        return redirect(url_for("login"))

    if session.get("role") != "user":

        flash("Only regular user accounts can borrow books.", "error")
        return redirect(url_for("home"))

    connection = get_db_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        book = connection.execute("""
            SELECT id FROM books
            WHERE id = ?
        """, (book_id,)).fetchone()

        if book is None:

            connection.rollback()

            flash("Book not found.", "error")
            return redirect(url_for("home"))

        existing_borrow = connection.execute("""
            SELECT id FROM borrowed_books
            WHERE book_id = ?
            AND status = 'Borrowed'
        """, (book_id,)).fetchone()

        if existing_borrow:

            connection.rollback()

            flash("Sorry, this book is currently borrowed.", "error")
            return redirect(url_for("home"))

        user_id = session["user_id"]
        borrow_date = date.today().isoformat()

        connection.execute("""
            INSERT INTO borrowed_books
            (user_id, book_id, borrow_date, status)
            VALUES (?, ?, ?, ?)
        """, (user_id, book_id, borrow_date, "Borrowed"))

        connection.commit()

        flash("Book borrowed successfully!", "success")

        return redirect(url_for("user_dashboard"))

    except sqlite3.Error:

        connection.rollback()

        app.logger.exception("Error while borrowing book.")

        flash("Something went wrong while borrowing the book.", "error")

        return redirect(url_for("home"))

    finally:

        connection.close()



@app.route("/return-book/<int:borrow_id>", methods=["POST"])
def return_book(borrow_id):

    if "user_id" not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for("login"))

    if session.get("role") != "user":
        flash("Only regular users can return books.", "danger")
        return redirect(url_for("home"))

    connection = get_db_connection()

    try:

        borrowed_book = connection.execute(
            """
            SELECT *
            FROM borrowed_books
            WHERE id = ?
            AND user_id = ?
            AND status = 'Borrowed'
            """,
            (borrow_id, session["user_id"])
        ).fetchone()

        if borrowed_book is None:

            flash("Borrowed book not found.", "danger")

            return redirect(url_for("user_dashboard"))

        connection.execute(
            """
            UPDATE borrowed_books
            SET status = 'Returned',
                return_date = ?
            WHERE id = ?
            AND user_id = ?
            """,
            (
                date.today().isoformat(),
                borrow_id,
                session["user_id"]
            )
        )

        connection.commit()

        flash("Book returned successfully!", "success")

    except sqlite3.Error:

        connection.rollback()

        flash("Something went wrong while returning the book.", "danger")

    finally:

        connection.close()

    return redirect(url_for("user_dashboard"))

@app.route("/user-dashboard")
def user_dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "user":
        return redirect(url_for("admin"))

    connection = get_db_connection()

    books = connection.execute(
        "SELECT * FROM books ORDER BY id DESC"
    ).fetchall()

    borrowed_books = connection.execute(
        """
        SELECT
            borrowed_books.id AS borrow_id,
            borrowed_books.borrow_date,
            borrowed_books.return_date,
            borrowed_books.status,
            books.id AS book_id,
            books.title,
            books.author,
            books.subject,
            books.date
        FROM borrowed_books
        JOIN books
            ON borrowed_books.book_id = books.id
        WHERE borrowed_books.user_id = ?
        ORDER BY borrowed_books.id DESC
        """,
        (session["user_id"],)
    ).fetchall()

    connection.close()

    return render_template(
        "user_dashboard.html",
        books=books,
        borrowed_books=borrowed_books
    )



@app.route("/logout")
def logout():

    session.clear()

    flash("You have successfully logged out.", "success")

    return redirect(url_for("login"))



if __name__ == "__main__":

    create_users_table()
    create_table()
    create_borrowed_books_table()
    create_owner_account()

    app.run(debug=True)
