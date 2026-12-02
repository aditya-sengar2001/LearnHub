from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("course/<slug:slug>/", views.course_detail, name="course_detail"),
    path("course/<slug:slug>/review/", views.add_review, name="add_review"),
    path("course/<slug:slug>/buy/", views.start_payment, name="start_payment"),
    path("course/<slug:slug>/verify/", views.payment_verify, name="payment_verify"),
    path("learn/<slug:slug>/", views.learn, name="learn"),
    path("learn/<slug:slug>/lesson/<int:lesson_id>/", views.lesson_view, name="lesson"),
    path("learn/<slug:slug>/lesson/<int:lesson_id>/complete/", views.complete_lesson, name="complete_lesson"),
    path("learn/<slug:slug>/quiz/", views.quiz_view, name="quiz"),
]
