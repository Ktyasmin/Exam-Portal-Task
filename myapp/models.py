from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import random
import string

# Category Model (Subject/Package)
class Category(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['name']
    
    def __str__(self):
        return self.name

# Exam Model
class Exam(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='exams')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    duration_minutes = models.IntegerField(help_text="Exam duration in minutes")
    questions_to_display = models.IntegerField(help_text="Number of questions to show to users")
    passing_marks = models.IntegerField(default=50)
    
    # Date range for exam availability
    start_date = models.DateTimeField(help_text="Exam available from this date")
    end_date = models.DateTimeField(help_text="Exam available until this date")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.category.name} - {self.title}"
    
    def is_active(self):
        """Check if exam is currently available"""
        now = timezone.now()
        return self.start_date <= now <= self.end_date
    
    def get_random_questions(self):
        """Get random questions for the exam"""
        all_questions = self.questions.all()
        count = min(self.questions_to_display, all_questions.count())
        return random.sample(list(all_questions), count)

# Question Model
class Question(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='questions')
    question_text = models.TextField()
    question_image = models.ImageField(upload_to='questions/', blank=True, null=True)
    marks = models.IntegerField(default=1)
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['order', 'id']
    
    def __str__(self):
        return f"Q{self.id}: {self.question_text[:50]}"

# Option Model
class Option(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='options')
    option_text = models.CharField(max_length=500, blank=True)
    option_image = models.ImageField(upload_to='options/', blank=True, null=True)
    is_correct = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.option_text[:30]} - {'✓' if self.is_correct else '✗'}"

# Exam Attempt Model
class ExamAttempt(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='attempts')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exam_attempts')
    unique_exam_id = models.CharField(max_length=10, unique=True, editable=False)
    
    start_time = models.DateTimeField(auto_now_add=True)
    end_time = models.DateTimeField(null=True, blank=True)
    
    score = models.IntegerField(default=0)
    total_marks = models.IntegerField(default=0)
    
    is_completed = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-start_time']
    
    def save(self, *args, **kwargs):
        if not self.unique_exam_id:
            self.unique_exam_id = self.generate_unique_id()
        super().save(*args, **kwargs)
    
    def generate_unique_id(self):
        """Generate unique exam ID"""
        while True:
            exam_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
            if not ExamAttempt.objects.filter(unique_exam_id=exam_id).exists():
                return exam_id
    
    def __str__(self):
        return f"{self.user.username} - {self.exam.title} - {self.unique_exam_id}"
    
    def calculate_score(self):
        """Calculate total score for this attempt"""
        correct_answers = self.answers.filter(is_correct=True)
        self.score = sum(answer.question.marks for answer in correct_answers)
        self.total_marks = sum(answer.question.marks for answer in self.answers.all())
        self.save()

# Answer Model
class Answer(models.Model):
    attempt = models.ForeignKey(ExamAttempt, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_option = models.ForeignKey(Option, on_delete=models.CASCADE, null=True, blank=True)
    is_correct = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ('attempt', 'question')
    
    def __str__(self):
        return f"{self.attempt.unique_exam_id} - Q{self.question.id}"
