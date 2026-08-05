from flask import Flask, render_template, request, redirect, session # type: ignore
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "secretkey"

# ---------------- DATABASE ----------------
def init_db():
    conn = sqlite3.connect("jars.db")
    c = conn.cursor()

    # Users table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
    ''')

    # Account table
    c.execute('''
        CREATE TABLE IF NOT EXISTS account (
            user_id INTEGER,
            balance REAL DEFAULT 0,
            goal REAL DEFAULT 0
        )
    ''')

    # Transactions table
    c.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            type TEXT,
            amount REAL,
            date TEXT
        )
    ''')

    conn.commit()
    conn.close()

init_db()

# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("jars.db")
        c = conn.cursor()
        c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
        conn.commit()

        user_id = c.lastrowid
        c.execute("INSERT INTO account (user_id, balance, goal) VALUES (?, 0, 0)", (user_id,))
        conn.commit()

        conn.close()
        return redirect("/login")

    return render_template("register.html")

# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("jars.db")
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()

        if user:
            session["user_id"] = user[0]
            return redirect("/dashboard")

    return render_template("login.html")

# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("jars.db")
    c = conn.cursor()

    c.execute("SELECT balance, goal FROM account WHERE user_id=?", (session["user_id"],))
    account = c.fetchone()

    c.execute("SELECT type, amount, date FROM transactions WHERE user_id=?", (session["user_id"],))
    transactions = c.fetchall()

    conn.close()

    return render_template("dashboard.html", account=account, transactions=transactions)

# ---------------- ADD MONEY ----------------
@app.route("/add_money", methods=["POST"])
def add_money():
    amount = float(request.form["amount"])

    conn = sqlite3.connect("jars.db")
    c = conn.cursor()

    c.execute("UPDATE account SET balance = balance + ? WHERE user_id=?", (amount, session["user_id"]))
    c.execute("INSERT INTO transactions (user_id, type, amount, date) VALUES (?, 'Deposit', ?, ?)",
              (session["user_id"], amount, datetime.now()))
    conn.commit()
    conn.close()

    return redirect("/dashboard")

# ---------------- WITHDRAW MONEY ----------------
@app.route("/withdraw_money", methods=["POST"])
def withdraw_money():
    amount = float(request.form["amount"])

    conn = sqlite3.connect("jars.db")
    c = conn.cursor()

    c.execute("SELECT balance FROM account WHERE user_id=?", (session["user_id"],))
    balance = c.fetchone()[0]

    if balance >= amount:
        c.execute("UPDATE account SET balance = balance - ? WHERE user_id=?", (amount, session["user_id"]))
        c.execute("INSERT INTO transactions (user_id, type, amount, date) VALUES (?, 'Withdraw', ?, ?)",
                  (session["user_id"], amount, datetime.now()))
        conn.commit()

    conn.close()
    return redirect("/dashboard")

# ---------------- SET GOAL ----------------
@app.route("/set_goal", methods=["POST"])
def set_goal():
    goal = float(request.form["goal"])

    conn = sqlite3.connect("jars.db")
    c = conn.cursor()
    c.execute("UPDATE account SET goal=? WHERE user_id=?", (goal, session["user_id"]))
    conn.commit()
    conn.close()

    return redirect("/dashboard")

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


if __name__ == "__main__":
    app.run(debug=True)