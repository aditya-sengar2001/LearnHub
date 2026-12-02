from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from courses.models import Category, Course, Lesson, Question, Quiz

VIDEO = "https://www.youtube.com/watch?v=rfscVS0vtbw"  # replace with your own videos in /admin


class Command(BaseCommand):
    help = "Create an admin user and sample courses"

    def handle(self, *args, **opts):
        admin, made = User.objects.get_or_create(username="admin", defaults={"is_staff": True, "is_superuser": True})
        if made:
            admin.set_password("admin123")
            admin.save()
        cat, _ = Category.objects.get_or_create(name="Programming")
        web, _ = Category.objects.get_or_create(name="Web Development")

        py, _ = Course.objects.get_or_create(slug="python-basics", defaults=dict(
            title="Python Basics", instructor=admin, category=cat, price=0,
            description="Start from zero: variables, loops, functions and small programs. Free for everyone."))
        dj, _ = Course.objects.get_or_create(slug="django-full-stack", defaults=dict(
            title="Django Full Stack Bootcamp", instructor=admin, category=web, price=499,
            description="Build and deploy real Django apps with MySQL, MongoDB, Bootstrap and payments."))

        for course, titles in ((py, ["Install Python", "Variables and types", "Loops and functions"]),
                               (dj, ["Project setup", "Models and admin", "Views and templates", "Payments with Razorpay"])):
            if not course.lessons.exists():
                for i, t in enumerate(titles, 1):
                    Lesson.objects.create(course=course, title=t, video_url=VIDEO, order=i,
                                          notes=f"Notes for '{t}'. Edit these in the admin panel.")

        if not hasattr(py, "quiz"):
            quiz = Quiz.objects.create(course=py, title="Python Basics Quiz", pass_percent=60)
            data = [("Which keyword defines a function?", "func", "def", "define", "fn", "B"),
                    ("What does len([1, 2, 3]) return?", "2", "3", "4", "Error", "B"),
                    ("Which is a valid variable name?", "2name", "my-name", "my_name", "my name", "C")]
            for text, a, b, c, d, ans in data:
                Question.objects.create(quiz=quiz, text=text, option_a=a, option_b=b, option_c=c, option_d=d, correct=ans)
        self.stdout.write(self.style.SUCCESS("Done. Admin login: admin / admin123"))
