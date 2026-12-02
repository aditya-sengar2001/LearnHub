from django.contrib import admin
from .models import *


class LessonInline(admin.TabularInline):
    model = Lesson
    extra = 1


class QuestionInline(admin.StackedInline):
    model = Question
    extra = 1


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "price", "is_published")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [LessonInline]

    def save_model(self, request, obj, form, change):
        if not obj.instructor_id:
            obj.instructor = request.user
        super().save_model(request, obj, form, change)


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    inlines = [QuestionInline]


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("order_id", "user", "course", "amount", "status", "created")
    list_filter = ("status",)


admin.site.register([Category, Enrollment, LessonProgress, QuizAttempt])
