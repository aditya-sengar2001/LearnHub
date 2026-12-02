import uuid
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import mongo
from .models import (Category, Course, Enrollment, Lesson, LessonProgress, Payment,
                     QuizAttempt)


def _enrolled(user, course):
    return user.is_authenticated and Enrollment.objects.filter(user=user, course=course).exists()


def _razorpay():
    import razorpay
    return razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))


# ---------- public pages ----------
def home(request):
    q = request.GET.get("q", "").strip()
    cat = request.GET.get("category", "")
    courses = Course.objects.filter(is_published=True).select_related("category", "instructor")
    if q:
        courses = courses.filter(Q(title__icontains=q) | Q(description__icontains=q))
    if cat:
        courses = courses.filter(category__slug=cat)
    return render(request, "home.html", {"courses": courses, "categories": Category.objects.all(), "q": q, "cat": cat})


def register(request):
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        messages.success(request, "Welcome to LearnHub! Pick a course to start.")
        return redirect("home")
    return render(request, "registration/register.html", {"form": form})


def course_detail(request, slug):
    course = get_object_or_404(Course, slug=slug, is_published=True)
    reviews = mongo.get_reviews(course.id)
    avg = round(sum(r["rating"] for r in reviews) / len(reviews), 1) if reviews else None
    return render(request, "course_detail.html", {
        "course": course, "lessons": course.lessons.all(), "enrolled": _enrolled(request.user, course),
        "reviews": reviews, "avg": avg,
    })


@login_required
@require_POST
def add_review(request, slug):
    course = get_object_or_404(Course, slug=slug)
    if not _enrolled(request.user, course):
        messages.warning(request, "Enroll in the course before reviewing it.")
    else:
        rating = max(1, min(5, int(request.POST.get("rating", 5))))
        ok = mongo.add_review(course.id, request.user.username, rating, request.POST.get("comment", "")[:500])
        messages.success(request, "Review posted.") if ok else messages.error(request, "Reviews are unavailable right now (is MongoDB running?).")
    return redirect("course_detail", slug=slug)


# ---------- payments ----------
@login_required
def start_payment(request, slug):
    course = get_object_or_404(Course, slug=slug, is_published=True)
    if _enrolled(request.user, course):
        return redirect("learn", slug=slug)
    if course.is_free:
        Enrollment.objects.get_or_create(user=request.user, course=course)
        messages.success(request, f"You're enrolled in {course.title}.")
        return redirect("learn", slug=slug)

    ctx = {"course": course, "demo": not settings.RAZORPAY_KEY_ID}
    if not ctx["demo"]:
        amount_paise = int(course.price * 100)
        order = _razorpay().order.create({"amount": amount_paise, "currency": "INR", "payment_capture": 1})
        Payment.objects.create(user=request.user, course=course, order_id=order["id"], amount=course.price)
        ctx.update(key=settings.RAZORPAY_KEY_ID, order_id=order["id"], amount=amount_paise)
    return render(request, "pay.html", ctx)


@login_required
@require_POST
def payment_verify(request, slug):
    course = get_object_or_404(Course, slug=slug)

    if not settings.RAZORPAY_KEY_ID:  # demo mode: no real money
        Payment.objects.create(user=request.user, course=course, order_id=f"demo_{uuid.uuid4().hex[:12]}",
                               amount=course.price, status="demo")
    else:
        import razorpay
        params = {k: request.POST.get(k, "") for k in
                  ("razorpay_order_id", "razorpay_payment_id", "razorpay_signature")}
        try:
            _razorpay().utility.verify_payment_signature(params)
        except razorpay.errors.SignatureVerificationError:
            messages.error(request, "Payment could not be verified. If money was deducted, contact support.")
            return redirect("course_detail", slug=slug)
        payment = get_object_or_404(Payment, order_id=params["razorpay_order_id"], user=request.user)
        payment.payment_id, payment.status = params["razorpay_payment_id"], "paid"
        payment.save()

    Enrollment.objects.get_or_create(user=request.user, course=course)
    messages.success(request, "Payment successful. Happy learning!")
    return redirect("learn", slug=slug)


# ---------- learning ----------
def _course_if_enrolled(request, slug):
    course = get_object_or_404(Course, slug=slug)
    return course, _enrolled(request.user, course)


@login_required
def learn(request, slug):
    course, ok = _course_if_enrolled(request, slug)
    if not ok:
        return redirect("course_detail", slug=slug)
    first = course.lessons.first()
    if not first:
        messages.info(request, "This course has no lessons yet.")
        return redirect("course_detail", slug=slug)
    done = LessonProgress.objects.filter(user=request.user, lesson__course=course).values_list("lesson_id", flat=True)
    resume = course.lessons.exclude(id__in=done).first() or first
    return redirect("lesson", slug=slug, lesson_id=resume.id)


@login_required
def lesson_view(request, slug, lesson_id):
    course, ok = _course_if_enrolled(request, slug)
    if not ok:
        messages.warning(request, "Enroll to watch this lesson.")
        return redirect("course_detail", slug=slug)
    lesson = get_object_or_404(Lesson, id=lesson_id, course=course)
    done_ids = set(LessonProgress.objects.filter(user=request.user, lesson__course=course)
                   .values_list("lesson_id", flat=True))
    return render(request, "lesson.html", {
        "course": course, "lesson": lesson, "lessons": course.lessons.all(), "done_ids": done_ids,
        "progress": course.progress_for(request.user),
    })


@login_required
@require_POST
def complete_lesson(request, slug, lesson_id):
    course, ok = _course_if_enrolled(request, slug)
    if not ok:
        return redirect("course_detail", slug=slug)
    lesson = get_object_or_404(Lesson, id=lesson_id, course=course)
    LessonProgress.objects.get_or_create(user=request.user, lesson=lesson)
    nxt = course.lessons.filter(Q(order__gt=lesson.order) | Q(order=lesson.order, id__gt=lesson.id)).first()
    if nxt:
        return redirect("lesson", slug=slug, lesson_id=nxt.id)
    messages.success(request, "You finished every lesson!")
    return redirect("quiz", slug=slug) if hasattr(course, "quiz") else redirect("dashboard")


@login_required
def quiz_view(request, slug):
    course, ok = _course_if_enrolled(request, slug)
    if not ok or not hasattr(course, "quiz"):
        return redirect("course_detail", slug=slug)
    quiz = course.quiz
    questions = list(quiz.questions.all())
    attempt = None
    if request.method == "POST":
        score = sum(1 for q in questions if request.POST.get(f"q{q.id}") == q.correct)
        pct = int(score * 100 / len(questions)) if questions else 0
        attempt = QuizAttempt.objects.create(user=request.user, quiz=quiz, score=score,
                                             total=len(questions), passed=pct >= quiz.pass_percent)
    history = QuizAttempt.objects.filter(user=request.user, quiz=quiz)[:5]
    return render(request, "quiz.html", {"course": course, "quiz": quiz, "questions": questions,
                                         "attempt": attempt, "history": history})


@login_required
def dashboard(request):
    enrollments = Enrollment.objects.filter(user=request.user).select_related("course")
    rows = [(e.course, e.course.progress_for(request.user)) for e in enrollments]
    return render(request, "dashboard.html", {"rows": rows})
