from django.contrib import admin
from .models import Category, Exam, Question, Option, ExamAttempt, Answer

# Category Admin
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_at']
    search_fields = ['name']
    ordering = ['name']

# Inline for Options in Question
class OptionInline(admin.TabularInline):
    model = Option
    extra = 4
    fields = ['option_text', 'option_image', 'is_correct']

# Question Admin
@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['id', 'exam', 'question_text_short', 'marks', 'order']
    list_filter = ['exam__category', 'exam']
    search_fields = ['question_text']
    ordering = ['exam', 'order', 'id']
    inlines = [OptionInline]
    
    def question_text_short(self, obj):
        return obj.question_text[:50] + '...' if len(obj.question_text) > 50 else obj.question_text
    question_text_short.short_description = 'Question'

# Inline for Questions in Exam
class QuestionInline(admin.StackedInline):
    model = Question
    extra = 1
    fields = ['question_text', 'question_image', 'marks', 'order']
    show_change_link = True

# Exam Admin
@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'duration_minutes', 'questions_to_display', 
                    'start_date', 'end_date', 'is_active_status']
    list_filter = ['category', 'start_date', 'end_date']
    search_fields = ['title', 'description']
    ordering = ['-created_at']
    date_hierarchy = 'start_date'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('category', 'title', 'description')
        }),
        ('Exam Settings', {
            'fields': ('duration_minutes', 'questions_to_display', 'passing_marks')
        }),
        ('Availability Period', {
            'fields': ('start_date', 'end_date'),
            'description': 'Set the date range when this exam will be available to users'
        }),
    )
    
    def is_active_status(self, obj):
        return obj.is_active()
    is_active_status.boolean = True
    is_active_status.short_description = 'Currently Active'

# Answer Inline for ExamAttempt
class AnswerInline(admin.TabularInline):
    model = Answer
    extra = 0
    fields = ['question', 'selected_option', 'is_correct']
    readonly_fields = ['question', 'selected_option', 'is_correct']
    can_delete = False

# ExamAttempt Admin
@admin.register(ExamAttempt)
class ExamAttemptAdmin(admin.ModelAdmin):
    list_display = ['unique_exam_id', 'user', 'exam', 'score', 'total_marks', 
                    'is_completed', 'start_time']
    list_filter = ['is_completed', 'exam__category', 'exam']
    search_fields = ['unique_exam_id', 'user__username', 'exam__title']
    readonly_fields = ['unique_exam_id', 'start_time', 'end_time', 'score', 'total_marks']
    ordering = ['-start_time']
    date_hierarchy = 'start_time'
    inlines = [AnswerInline]
    
    def has_add_permission(self, request):
        return False

# Option Admin
@admin.register(Option)
class OptionAdmin(admin.ModelAdmin):
    list_display = ['id', 'question', 'option_text_short', 'is_correct']
    list_filter = ['is_correct', 'question__exam']
    search_fields = ['option_text']
    
    def option_text_short(self, obj):
        return obj.option_text[:40] + '...' if len(obj.option_text) > 40 else obj.option_text
    option_text_short.short_description = 'Option Text'

# Answer Admin
@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ['attempt', 'question', 'selected_option', 'is_correct']
    list_filter = ['is_correct', 'attempt__exam']
    readonly_fields = ['attempt', 'question', 'selected_option', 'is_correct']
    
    def has_add_permission(self, request):
        return False

# Customize Admin Site
admin.site.site_header = "Exam Portal Administration"
admin.site.site_title = "Exam Portal Admin"
admin.site.index_title = "Welcome to Exam Portal Administration"
