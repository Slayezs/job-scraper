import requests
from bs4 import BeautifulSoup
from db import get_connection

def scrape_jobs():
    url = "https://realpython.github.io/fake-jobs/"
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')

    job_elements = soup.find_all('div', class_='card-content')

    conn = get_connection()
    cursor = conn.cursor()

    for job in job_elements:
        title = job.find('h2', class_='title').text.strip()
        company = job.find('h3', class_='company').text.strip()
        location = job.find('p', class_='location').text.strip()
        link = job.find('a')['href']

        cursor.execute("INSERT INTO jobs (title, company, location, link) VALUES (%s, %s, %s, %s)",
                       (title, company, location, link))

    conn.commit()
    conn.close()
    print("✅ Scraping completed and data saved to database.")
