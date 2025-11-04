from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from flask_bcrypt import Bcrypt
from db import get_connection, create_tables
from models import User
from scraper import scrape_jobs
import math

app = Flask(__name__)
app.secret_key = "your_secret_key"

login_manager = LoginManager(app)
login_manager.login_view = "login"
bcrypt = Bcrypt(app)

@login_manager.user_loader
def load_user(user_id):
    user = User.get_by_id(user_id)
    if user:
        return User(user['id'], user['username'])
    return None

@app.route('/')
def index():
    search = request.args.get('search', '')
    sort_by = request.args.get('sort', 'title')
    page = int(request.args.get('page', 1))
    per_page = 10

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    query = "SELECT * FROM jobs"
    params = []

    if search:
        query += " WHERE title LIKE %s OR company LIKE %s OR location LIKE %s"
        params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])

    query += f" ORDER BY {sort_by} ASC LIMIT %s OFFSET %s"
    params.extend([per_page, (page - 1) * per_page])

    cursor.execute(query, params)
    jobs = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) AS total FROM jobs")
    total_jobs = cursor.fetchone()['total']

    conn.close()

    total_pages = math.ceil(total_jobs / per_page)

    return render_template('index.html', jobs=jobs, search=search, sort_by=sort_by, 
                           page=page, total_pages=total_pages)

# ---------- AUTH ROUTES ----------

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = bcrypt.generate_password_hash(request.form['password']).decode('utf-8')

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO users (username, password_hash) VALUES (%s, %s)", (username, password))
        conn.commit()
        conn.close()

        flash("Registration successful! Please log in.")
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user_data = User.get_by_username(username)

        if user_data and bcrypt.check_password_hash(user_data['password_hash'], password):
            user = User(user_data['id'], user_data['username'])
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash("Invalid username or password.")
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))


# ---------- SAVE JOB FEATURE ----------

@app.route('/save_job/<int:job_id>')
@login_required
def save_job(job_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO saved_jobs (user_id, job_id) VALUES (%s, %s)", (current_user.id, job_id))
    conn.commit()
    conn.close()
    flash("Job saved successfully!")
    return redirect(url_for('index'))

@app.route('/saved_jobs')
@login_required
def saved_jobs():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT jobs.* FROM saved_jobs 
        JOIN jobs ON saved_jobs.job_id = jobs.id 
        WHERE saved_jobs.user_id = %s
    """, (current_user.id,))
    jobs = cursor.fetchall()
    conn.close()
    return render_template('saved_jobs.html', jobs=jobs)

@app.route('/scrape')
def scrape():
    scrape_jobs()
    return redirect(url_for('index'))

if __name__ == '__main__':
    create_tables()
    app.run(debug=True)
