from django.contrib import admin
from .models import User, Question, Tag, Option, Course, Test, TestQuestion, Attempt, Answer, Result, QuestionStatistics

admin.site.register(User)   
admin.site.register(Question)
admin.site.register(Tag)
admin.site.register(Option)
admin.site.register(Course)
admin.site.register(Test)
admin.site.register(TestQuestion)

@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display = ('id', 'student', 'test', 'started_at', 'finished_at')
    list_filter = ('test', 'student')


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ('id', 'attempt', 'question', 'selected_option', 'response_time', 'is_correct')
    list_filter = ('is_correct',)


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ('id', 'attempt', 'score', 'standard_error')


@admin.register(QuestionStatistics)
class QuestionStatisticsAdmin(admin.ModelAdmin):
    list_display = ('question', 'total_answers', 'correct_answers', 'difficulty_index')