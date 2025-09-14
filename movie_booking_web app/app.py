from flask import Flask, render_template, request, redirect, url_for
import sqlite3
import threading

app = Flask(__name__)
lock = threading.Lock()

DB_NAME = "app.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # Theaters
    c.execute('''CREATE TABLE IF NOT EXISTS theaters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL
                )''')
    # Halls
    c.execute('''CREATE TABLE IF NOT EXISTS halls (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    theater_id INTEGER,
                    name TEXT NOT NULL,
                    rows INTEGER,
                    seats_per_row INTEGER,
                    FOREIGN KEY(theater_id) REFERENCES theaters(id)
                )''')
    # Movies
    c.execute('''CREATE TABLE IF NOT EXISTS movies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    price REAL NOT NULL
                )''')
    # Shows
    c.execute('''CREATE TABLE IF NOT EXISTS shows (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    movie_id INTEGER,
                    hall_id INTEGER,
                    show_time TEXT NOT NULL,
                    FOREIGN KEY(movie_id) REFERENCES movies(id),
                    FOREIGN KEY(hall_id) REFERENCES halls(id)
                )''')
    # Seats
    c.execute('''CREATE TABLE IF NOT EXISTS seats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    show_id INTEGER,
                    row INTEGER,
                    col INTEGER,
                    booked INTEGER DEFAULT 0,
                    FOREIGN KEY(show_id) REFERENCES shows(id)
                )''')
    conn.commit()
    conn.close()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/book/<int:show_id>", methods=["GET", "POST"])
def book(show_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    if request.method == "POST":
        selected_seats = request.form.getlist("seats")
        with lock:
            for seat_id in selected_seats:
                c.execute("SELECT booked FROM seats WHERE id=? AND show_id=?", (seat_id, show_id))
                row = c.fetchone()
                if row and row[0] == 0:
                    c.execute("UPDATE seats SET booked=1 WHERE id=? AND show_id=?", (seat_id, show_id))
                else:
                    conn.rollback()
                    conn.close()
                    return "Error: One or more seats already booked."
            conn.commit()
        conn.close()
        return redirect(url_for("confirmation", show_id=show_id, seats=",".join(selected_seats)))

    c.execute("SELECT id, row, col, booked FROM seats WHERE show_id=?", (show_id,))
    seats = c.fetchall()
    conn.close()
    return render_template("book.html", seats=seats, show_id=show_id)

@app.route("/confirmation/<int:show_id>/<seats>")
def confirmation(show_id, seats):
    return render_template("confirmation.html", show_id=show_id, seats=seats.split(","))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
