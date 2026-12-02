# LearnHub: Online Learning Platform (Django)

Courses, YouTube video lessons, enrollment, progress tracking, quizzes and Razorpay payments.

**Stack:** Python, Django, HTML/CSS/JS, Bootstrap 5, MySQL (main data), MongoDB (course reviews), Razorpay.

## Quick start

```bash
python -m venv venv
venv\Scripts\activate          # Windows   (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
cp .env.example .env           # Windows: copy .env.example .env
python manage.py migrate
python manage.py seed_demo     # creates admin/admin123 + sample courses
python manage.py runserver
```

Open http://127.0.0.1:8000 and the admin at http://127.0.0.1:8000/admin (admin / admin123).

By default it runs on SQLite so you can start instantly.

## Use MySQL
1. Create a database: `CREATE DATABASE learnhub CHARACTER SET utf8mb4;`
2. In `.env` set `DB_ENGINE=mysql` and fill `DB_USER`, `DB_PASSWORD`, etc.
3. Run `python manage.py migrate` again.

## Use MongoDB (reviews)
Start MongoDB locally (or use a free Atlas cluster) and set `MONGO_URI` in `.env`. If Mongo is off, the site works but reviews show a friendly error.

## Razorpay payments
- No keys set: **demo mode** (a fake "Complete demo payment" button, nothing charged).
- Real test payments: create test keys at dashboard.razorpay.com, put them in `.env`
  (`RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`). Test card: 4111 1111 1111 1111, any future date, any CVV.
- The server verifies Razorpay's signature before enrolling the student.

## How to add content
Log in to `/admin`: add a Category, then a Course with Lessons (paste YouTube links), then a Quiz with Questions.
The sample lessons all use one placeholder video, so replace them with your own.

## Project structure
```
learnhub/        settings, urls
courses/         models, views, admin, mongo.py (reviews), seed_demo command
templates/       base, home, course_detail, pay, lesson, quiz, dashboard, auth pages
static/css/      style.css
```

## Ideas to extend
Certificates (PDF) after passing the quiz, instructor dashboard with earnings, coupon codes,
Razorpay webhooks, email receipts, Django REST API, deploy on Render/Railway.
