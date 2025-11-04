from flask import Flask, render_template, request
from db import get_connection, create_table
from scraper import scrape_jobs

app = Flask(__name__)

@app.route('/')
def index():
    search = request.args.get('search', '')

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    if search:
        cursor.execute("SELECT * FROM jobs WHERE title LIKE %s OR company LIKE %s OR location LIKE %s",
                       (f'%{search}%', f'%{search}%', f'%{search}%'))
    else:
        cursor.execute("SELECT * FROM jobs")

    jobs = cursor.fetchall()
    conn.close()

    return render_template('index.html', jobs=jobs, search=search)

@app.route('/scrape')
def scrape():
    scrape_jobs()
    return "Scraping completed! <a href='/'>Go Back</a>"

if __name__ == '__main__':
    create_table()
    app.run(debug=True)
