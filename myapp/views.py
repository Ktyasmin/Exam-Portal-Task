from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse
from .models import Category, Exam, Question, Option, ExamAttempt, Answer
from datetime import datetime, timedelta
import json

# User Registration
def register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password2 = request.POST.get('password2')
        
        if password == password2:
            if User.objects.filter(username=username).exists():
                messages.error(request, 'Username already exists')
            elif User.objects.filter(email=email).exists():
                messages.error(request, 'Email already exists')
            else:
                user = User.objects.create_user(username=username, email=email, password=password)
                user.save()
                messages.success(request, 'Registration successful! Please login.')
                return redirect('login')
        else:
            messages.error(request, 'Passwords do not match')
    
    return render(request, 'register.html')

# User Logout
def user_logout(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully')
    return redirect('index')

# User Login
def user_login(request):
    if request.user.is_authenticated:
        return redirect('user_dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            if user.is_staff:
                messages.error(request, 'Admin users should use admin login')
            else:
                login(request, user)
                return redirect('user_dashboard')
        else:
            messages.error(request, 'Invalid username or password')
    
    return render(request, 'login.html')

# Index Page - Landing Page with Hero
def index(request):
    return render(request, 'landing.html')

# User Dashboard - Display Categories
@login_required
def user_dashboard(request):
    if request.user.is_staff:
        return redirect('admin_dashboard')
    
    categories = Category.objects.all()
    search_query = request.GET.get('exam_id', '')
    
    # Get user's recent attempts
    recent_attempts = ExamAttempt.objects.filter(
        user=request.user, 
        is_completed=True
    ).select_related('exam').order_by('-end_time')[:5]
    
    context = {
        'categories': categories,
        'search_query': search_query,
        'recent_attempts': recent_attempts,
    }
    return render(request, 'user_dashboard.html', context)

# Exam List by Category
@login_required
def exam_list(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    now = timezone.now()
    
    # Get only active exams within date range
    exams = Exam.objects.filter(
        category=category,
        start_date__lte=now,
        end_date__gte=now
    )
    
    context = {
        'category': category,
        'exams': exams,
    }
    return render(request, 'exam_list.html', context)

# Start Exam - Create Exam Attempt
@login_required
def start_exam(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id)
    
    # Check if exam is active
    if not exam.is_active():
        messages.error(request, 'This exam is not currently available')
        return redirect('index')
    
    # Create new exam attempt
    attempt = ExamAttempt.objects.create(
        exam=exam,
        user=request.user
    )
    
    # Get random questions for this attempt
    questions = exam.get_random_questions()
    
    # Create answer placeholders for each question
    for question in questions:
        Answer.objects.create(
            attempt=attempt,
            question=question
        )
    
    return redirect('take_exam', attempt_id=attempt.id)

# Take Exam - Display Questions
@login_required
def take_exam(request, attempt_id):
    attempt = get_object_or_404(ExamAttempt, id=attempt_id, user=request.user)
    
    # Check if exam is already completed
    if attempt.is_completed:
        return redirect('view_result', attempt_id=attempt.id)
    
    # Check if exam time has expired
    elapsed_time = (timezone.now() - attempt.start_time).total_seconds() / 60
    if elapsed_time > attempt.exam.duration_minutes:
        # Auto-submit exam
        return redirect('submit_exam', attempt_id=attempt.id)
    
    # Get all questions for this attempt
    answers = attempt.answers.select_related('question').prefetch_related('question__options')
    
    # Calculate remaining time
    remaining_minutes = attempt.exam.duration_minutes - int(elapsed_time)
    
    context = {
        'attempt': attempt,
        'answers': answers,
        'remaining_minutes': remaining_minutes,
    }
    return render(request, 'take_exam.html', context)

# Submit Exam
@login_required
def submit_exam(request, attempt_id):
    attempt = get_object_or_404(ExamAttempt, id=attempt_id, user=request.user)
    
    if request.method == 'POST':
        # Process submitted answers
        for answer in attempt.answers.all():
            option_id = request.POST.get(f'question_{answer.question.id}')
            if option_id:
                option = get_object_or_404(Option, id=option_id)
                answer.selected_option = option
                answer.is_correct = option.is_correct
                answer.save()
        
        # Mark attempt as completed
        attempt.is_completed = True
        attempt.end_time = timezone.now()
        attempt.calculate_score()
        attempt.save()
        
        return redirect('view_result', attempt_id=attempt.id)
    
    # If GET request (auto-submit due to time expiry)
    attempt.is_completed = True
    attempt.end_time = timezone.now()
    attempt.calculate_score()
    attempt.save()
    
    messages.warning(request, 'Exam time expired. Exam submitted automatically.')
    return redirect('view_result', attempt_id=attempt.id)

# View Result
@login_required
def view_result(request, attempt_id):
    attempt = get_object_or_404(ExamAttempt, id=attempt_id, user=request.user)
    
    if not attempt.is_completed:
        return redirect('take_exam', attempt_id=attempt.id)
    
    # Get all answers with details
    answers = attempt.answers.select_related('question', 'selected_option').prefetch_related('question__options')
    
    # Calculate percentage
    percentage = (attempt.score / attempt.total_marks * 100) if attempt.total_marks > 0 else 0
    passed = attempt.score >= attempt.exam.passing_marks
    
    context = {
        'attempt': attempt,
        'answers': answers,
        'percentage': round(percentage, 2),
        'passed': passed,
    }
    return render(request, 'result.html', context)

# Search Result by Exam ID
@login_required
def search_result(request):
    exam_id = request.GET.get('exam_id', '').strip().upper()
    
    if exam_id:
        try:
            attempt = ExamAttempt.objects.get(unique_exam_id=exam_id, user=request.user, is_completed=True)
            return redirect('view_result', attempt_id=attempt.id)
        except ExamAttempt.DoesNotExist:
            messages.error(request, 'No exam found with this ID or exam not completed yet')
    else:
        messages.error(request, 'Please enter an exam ID')
    
    return redirect('index')


# ============= CUSTOM ADMIN VIEWS =============

# Admin Login
def admin_login(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('admin_dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_staff:
            login(request, user)
            return redirect('admin_dashboard')
        else:
            messages.error(request, 'Invalid credentials or not an admin user')
    
    return render(request, 'admin/admin_login.html')

# Admin Logout
def admin_logout(request):
    logout(request)
    messages.success(request, 'Logged out successfully')
    return redirect('index')

# Admin Dashboard
@login_required
def admin_dashboard(request):
    if not request.user.is_staff:
        messages.error(request, 'Access denied')
        return redirect('index')
    
    stats = {
        'total_categories': Category.objects.count(),
        'total_exams': Exam.objects.count(),
        'total_questions': Question.objects.count(),
        'total_attempts': ExamAttempt.objects.count(),
        'active_exams': Exam.objects.filter(start_date__lte=timezone.now(), end_date__gte=timezone.now()).count(),
    }
    
    recent_attempts = ExamAttempt.objects.select_related('user', 'exam').order_by('-start_time')[:10]
    
    context = {
        'stats': stats,
        'recent_attempts': recent_attempts,
    }
    return render(request, 'admin/dashboard.html', context)

# Admin - Category List
@login_required
def admin_categories(request):
    if not request.user.is_staff:
        return redirect('index')
    
    categories = Category.objects.all().order_by('name')
    return render(request, 'admin/categories.html', {'categories': categories})

# Admin - Add Category
@login_required
def admin_add_category(request):
    if not request.user.is_staff:
        return redirect('index')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        
        Category.objects.create(name=name, description=description)
        messages.success(request, 'Category created successfully')
        return redirect('admin_categories')
    
    return render(request, 'admin/add_category.html')

# Admin - Edit Category
@login_required
def admin_edit_category(request, category_id):
    if not request.user.is_staff:
        return redirect('index')
    
    category = get_object_or_404(Category, id=category_id)
    
    if request.method == 'POST':
        category.name = request.POST.get('name')
        category.description = request.POST.get('description', '')
        category.save()
        messages.success(request, 'Category updated successfully')
        return redirect('admin_categories')
    
    return render(request, 'admin/edit_category.html', {'category': category})

# Admin - Delete Category
@login_required
def admin_delete_category(request, category_id):
    if not request.user.is_staff:
        return redirect('index')
    
    category = get_object_or_404(Category, id=category_id)
    category.delete()
    messages.success(request, 'Category deleted successfully')
    return redirect('admin_categories')

# Admin - Exam List
@login_required
def admin_exams(request):
    if not request.user.is_staff:
        return redirect('index')
    
    exams = Exam.objects.select_related('category').all().order_by('-created_at')
    return render(request, 'admin/exams.html', {'exams': exams})

# Admin - Add Exam
@login_required
def admin_add_exam(request):
    if not request.user.is_staff:
        return redirect('index')
    
    if request.method == 'POST':
        category_id = request.POST.get('category')
        title = request.POST.get('title')
        description = request.POST.get('description', '')
        duration_minutes = request.POST.get('duration_minutes')
        questions_to_display = request.POST.get('questions_to_display')
        passing_marks = request.POST.get('passing_marks')
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        
        category = Category.objects.get(id=category_id)
        
        Exam.objects.create(
            category=category,
            title=title,
            description=description,
            duration_minutes=duration_minutes,
            questions_to_display=questions_to_display,
            passing_marks=passing_marks,
            start_date=start_date,
            end_date=end_date
        )
        messages.success(request, 'Exam created successfully')
        return redirect('admin_exams')
    
    categories = Category.objects.all()
    return render(request, 'admin/add_exam.html', {'categories': categories})

# Admin - Edit Exam
@login_required
def admin_edit_exam(request, exam_id):
    if not request.user.is_staff:
        return redirect('index')
    
    exam = get_object_or_404(Exam, id=exam_id)
    
    if request.method == 'POST':
        exam.category_id = request.POST.get('category')
        exam.title = request.POST.get('title')
        exam.description = request.POST.get('description', '')
        exam.duration_minutes = request.POST.get('duration_minutes')
        exam.questions_to_display = request.POST.get('questions_to_display')
        exam.passing_marks = request.POST.get('passing_marks')
        exam.start_date = request.POST.get('start_date')
        exam.end_date = request.POST.get('end_date')
        exam.save()
        messages.success(request, 'Exam updated successfully')
        return redirect('admin_exams')
    
    categories = Category.objects.all()
    return render(request, 'admin/edit_exam.html', {'exam': exam, 'categories': categories})

# Admin - Delete Exam
@login_required
def admin_delete_exam(request, exam_id):
    if not request.user.is_staff:
        return redirect('index')
    
    exam = get_object_or_404(Exam, id=exam_id)
    exam.delete()
    messages.success(request, 'Exam deleted successfully')
    return redirect('admin_exams')

# Admin - Question List
@login_required
def admin_questions(request, exam_id):
    if not request.user.is_staff:
        return redirect('index')
    
    exam = get_object_or_404(Exam, id=exam_id)
    questions = exam.questions.all().order_by('order', 'id')
    return render(request, 'admin/questions.html', {'exam': exam, 'questions': questions})

# Admin - Add Question
@login_required
def admin_add_question(request, exam_id):
    if not request.user.is_staff:
        return redirect('index')
    
    exam = get_object_or_404(Exam, id=exam_id)
    
    if request.method == 'POST':
        question_text = request.POST.get('question_text')
        question_image = request.FILES.get('question_image')
        marks = request.POST.get('marks', 1)
        order = request.POST.get('order', 0)
        
        question = Question.objects.create(
            exam=exam,
            question_text=question_text,
            question_image=question_image,
            marks=marks,
            order=order
        )
        
        # Create 4 options
        for i in range(1, 5):
            option_text = request.POST.get(f'option_{i}_text', '')
            option_image = request.FILES.get(f'option_{i}_image')
            is_correct = request.POST.get(f'option_{i}_correct') == 'on'
            
            Option.objects.create(
                question=question,
                option_text=option_text,
                option_image=option_image,
                is_correct=is_correct
            )
        
        messages.success(request, 'Question added successfully')
        return redirect('admin_questions', exam_id=exam_id)
    
    return render(request, 'admin/add_question.html', {'exam': exam})

# Admin - Edit Question
@login_required
def admin_edit_question(request, question_id):
    if not request.user.is_staff:
        return redirect('index')
    
    question = get_object_or_404(Question, id=question_id)
    options = question.options.all()
    
    if request.method == 'POST':
        question.question_text = request.POST.get('question_text')
        if request.FILES.get('question_image'):
            question.question_image = request.FILES.get('question_image')
        question.marks = request.POST.get('marks', 1)
        question.order = request.POST.get('order', 0)
        question.save()
        
        # Update options
        for option in options:
            option.option_text = request.POST.get(f'option_{option.id}_text', '')
            if request.FILES.get(f'option_{option.id}_image'):
                option.option_image = request.FILES.get(f'option_{option.id}_image')
            option.is_correct = request.POST.get(f'option_{option.id}_correct') == 'on'
            option.save()
        
        messages.success(request, 'Question updated successfully')
        return redirect('admin_questions', exam_id=question.exam.id)
    
    return render(request, 'admin/edit_question.html', {'question': question, 'options': options})

# Admin - Delete Question
@login_required
def admin_delete_question(request, question_id):
    if not request.user.is_staff:
        return redirect('index')
    
    question = get_object_or_404(Question, id=question_id)
    exam_id = question.exam.id
    question.delete()
    messages.success(request, 'Question deleted successfully')
    return redirect('admin_questions', exam_id=exam_id)

# Admin - View Attempts
@login_required
def admin_attempts(request):
    if not request.user.is_staff:
        return redirect('index')
    
    attempts = ExamAttempt.objects.select_related('user', 'exam').all().order_by('-start_time')
    return render(request, 'admin/attempts.html', {'attempts': attempts})
