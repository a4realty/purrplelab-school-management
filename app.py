from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from pathlib import Path
from functools import wraps

HERE = Path(__file__).resolve().parent
DB = HERE / "school.db"
app = Flask(__name__)
app.secret_key = "replace-with-a-long-random-secret-before-online-hosting"

def connect():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def setup():
    c = connect()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, password TEXT, role TEXT);
    CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY, code TEXT UNIQUE, name TEXT, class_name TEXT, section TEXT, parent_email TEXT);
    CREATE TABLE IF NOT EXISTS attendance(id INTEGER PRIMARY KEY, student_id INTEGER, date TEXT, status TEXT);
    CREATE TABLE IF NOT EXISTS fees(id INTEGER PRIMARY KEY, student_id INTEGER, month TEXT, due REAL, paid REAL, payment_date TEXT);
    CREATE TABLE IF NOT EXISTS homework(id INTEGER PRIMARY KEY, class_name TEXT, subject TEXT, title TEXT, due_date TEXT, description TEXT);
    CREATE TABLE IF NOT EXISTS results(id INTEGER PRIMARY KEY, student_id INTEGER, exam TEXT, subject TEXT, marks REAL, maximum REAL);
    """)
    if c.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        users = [
            ("School Admin","admin@purrplelab.demo","Admin@123","Admin"),
            ("Demo Teacher","teacher@purrplelab.demo","Teacher@123","Teacher"),
            ("Demo Accountant","accounts@purrplelab.demo","Accounts@123","Accountant"),
            ("Demo Parent","parent@purrplelab.demo","Parent@123","Parent")]
        for n,e,p,r in users:
            c.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                      (n,e,generate_password_hash(p),r))
        c.execute("INSERT INTO students(code,name,class_name,section,parent_email) VALUES(?,?,?,?,?)",
                  ("STU-1001","Aarav Mehta","Class 5","A","parent@purrplelab.demo"))
        c.execute("INSERT INTO students(code,name,class_name,section,parent_email) VALUES(?,?,?,?,?)",
                  ("STU-1002","Diya Nair","Class 5","A","parent2@purrplelab.demo"))
        c.execute("INSERT INTO homework(class_name,subject,title,due_date,description) VALUES(?,?,?,?,?)",
                  ("Class 5","English","Reading Practice","2027-01-05","Read the assigned chapter and write a short summary."))
        c.execute("INSERT INTO fees(student_id,month,due,paid,payment_date) VALUES(?,?,?,?,?)",
                  (1,"December 2026",5000,3000,"2026-12-18"))
    c.commit()
    c.close()

def require(*roles):
    def deco(fn):
        @wraps(fn)
        def wrapped(*a,**kw):
            if not session.get("uid"): return redirect(url_for("login"))
            if roles and session.get("role") not in roles:
                flash("You do not have access to that page.","error")
                return redirect(url_for("dashboard"))
            return fn(*a,**kw)
        return wrapped
    return deco

@app.route("/")
def home():
    return redirect(url_for("dashboard") if session.get("uid") else url_for("login"))

@app.route("/login",methods=["GET","POST"])
def login():
    if request.method=="POST":
        c=connect()
        u=c.execute("SELECT * FROM users WHERE lower(email)=lower(?)",(request.form["email"].strip(),)).fetchone()
        c.close()
        if u and check_password_hash(u["password"],request.form["password"]):
            session.clear()
            session.update(uid=u["id"],name=u["name"],email=u["email"],role=u["role"])
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.","error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
@require()
def dashboard():
    c=connect()
    if session["role"]=="Parent":
        students=c.execute("SELECT * FROM students WHERE lower(parent_email)=lower(?)",(session["email"],)).fetchall()
        ids=[s["id"] for s in students]
        fees=att=results=[]
        if ids:
            marks=",".join("?"*len(ids))
            fees=c.execute(f"SELECT fees.*,students.name FROM fees JOIN students ON students.id=fees.student_id WHERE student_id IN ({marks})",ids).fetchall()
            att=c.execute(f"SELECT attendance.*,students.name FROM attendance JOIN students ON students.id=attendance.student_id WHERE student_id IN ({marks}) ORDER BY date DESC",ids).fetchall()
            results=c.execute(f"SELECT results.*,students.name FROM results JOIN students ON students.id=results.student_id WHERE student_id IN ({marks})",ids).fetchall()
        hw=c.execute("SELECT * FROM homework WHERE class_name IN (SELECT class_name FROM students WHERE lower(parent_email)=lower(?))",(session["email"],)).fetchall()
        c.close()
        return render_template("parent.html",students=students,fees=fees,attendance=att,results=results,homework=hw)
    stats={"students":c.execute("SELECT COUNT(*) FROM students").fetchone()[0],
           "attendance":c.execute("SELECT COUNT(*) FROM attendance").fetchone()[0],
           "homework":c.execute("SELECT COUNT(*) FROM homework").fetchone()[0],
           "dues":c.execute("SELECT COALESCE(SUM(due-paid),0) FROM fees").fetchone()[0]}
    c.close()
    return render_template("dashboard.html",stats=stats)

@app.route("/students",methods=["GET","POST"])
@require("Admin")
def students():
    c=connect()
    if request.method=="POST":
        try:
            c.execute("INSERT INTO students(code,name,class_name,section,parent_email) VALUES(?,?,?,?,?)",
              (request.form["code"],request.form["name"],request.form.get("class_name"),request.form.get("section"),request.form.get("parent_email")))
            c.commit(); flash("Student added.","success")
        except sqlite3.IntegrityError: flash("That student ID already exists.","error")
        c.close(); return redirect(url_for("students"))
    rows=c.execute("SELECT * FROM students ORDER BY class_name,name").fetchall(); c.close()
    return render_template("students.html",rows=rows)

@app.route("/attendance",methods=["GET","POST"])
@require("Admin","Teacher")
def attendance():
    c=connect()
    if request.method=="POST":
        c.execute("INSERT INTO attendance(student_id,date,status) VALUES(?,?,?)",(request.form["student_id"],request.form["date"],request.form["status"]))
        c.commit(); c.close(); flash("Attendance saved.","success"); return redirect(url_for("attendance"))
    students=c.execute("SELECT * FROM students ORDER BY name").fetchall()
    rows=c.execute("SELECT attendance.*,students.name,students.code FROM attendance JOIN students ON students.id=attendance.student_id ORDER BY date DESC,id DESC").fetchall()
    c.close(); return render_template("attendance.html",students=students,rows=rows)

@app.route("/homework",methods=["GET","POST"])
@require("Admin","Teacher")
def homework():
    c=connect()
    if request.method=="POST":
        c.execute("INSERT INTO homework(class_name,subject,title,due_date,description) VALUES(?,?,?,?,?)",
          (request.form["class_name"],request.form["subject"],request.form["title"],request.form.get("due_date"),request.form.get("description")))
        c.commit(); c.close(); flash("Homework published.","success"); return redirect(url_for("homework"))
    rows=c.execute("SELECT * FROM homework ORDER BY due_date DESC").fetchall(); c.close()
    return render_template("homework.html",rows=rows)

@app.route("/fees",methods=["GET","POST"])
@require("Admin","Accountant")
def fees():
    c=connect()
    if request.method=="POST":
        c.execute("INSERT INTO fees(student_id,month,due,paid,payment_date) VALUES(?,?,?,?,?)",
          (request.form["student_id"],request.form["month"],request.form["due"],request.form["paid"],request.form.get("payment_date")))
        c.commit(); c.close(); flash("Fee record saved.","success"); return redirect(url_for("fees"))
    students=c.execute("SELECT * FROM students ORDER BY name").fetchall()
    rows=c.execute("SELECT fees.*,students.name,students.code,(due-paid) AS balance FROM fees JOIN students ON students.id=fees.student_id ORDER BY fees.id DESC").fetchall()
    c.close(); return render_template("fees.html",students=students,rows=rows)

@app.route("/results",methods=["GET","POST"])
@require("Admin","Teacher")
def results():
    c=connect()
    if request.method=="POST":
        c.execute("INSERT INTO results(student_id,exam,subject,marks,maximum) VALUES(?,?,?,?,?)",
          (request.form["student_id"],request.form["exam"],request.form["subject"],request.form["marks"],request.form["maximum"]))
        c.commit(); c.close(); flash("Result saved.","success"); return redirect(url_for("results"))
    students=c.execute("SELECT * FROM students ORDER BY name").fetchall()
    rows=c.execute("SELECT results.*,students.name,students.code FROM results JOIN students ON students.id=results.student_id ORDER BY results.id DESC").fetchall()
    c.close(); return render_template("results.html",students=students,rows=rows)

if __name__=="__main__":
    setup()
    import os\n    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
