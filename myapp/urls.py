from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Landing Page
    path('', views.index, name='index'),
    
    # User Authentication
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('register/', views.register, name='register'),
    
    # User Section
    path('dashboard/', views.user_dashboard, name='user_dashboard'),
    path('category/<int:category_id>/exams/', views.exam_list, name='exam_list'),
    path('exam/<int:exam_id>/start/', views.start_exam, name='start_exam'),
    path('exam/take/<int:attempt_id>/', views.take_exam, name='take_exam'),
    path('exam/submit/<int:attempt_id>/', views.submit_exam, name='submit_exam'),
    path('result/<int:attempt_id>/', views.view_result, name='view_result'),
    path('search-result/', views.search_result, name='search_result'),
    
    # Custom Admin Authentication
    path('custom-admin/login/', views.admin_login, name='admin_login'),
    path('custom-admin/logout/', views.admin_logout, name='admin_logout'),
    
    # Custom Admin Dashboard
    path('custom-admin/', views.admin_dashboard, name='admin_dashboard'),
    
    # Custom Admin - Categories
    path('custom-admin/categories/', views.admin_categories, name='admin_categories'),
    path('custom-admin/categories/add/', views.admin_add_category, name='admin_add_category'),
    path('custom-admin/categories/<int:category_id>/edit/', views.admin_edit_category, name='admin_edit_category'),
    path('custom-admin/categories/<int:category_id>/delete/', views.admin_delete_category, name='admin_delete_category'),
    
    # Custom Admin - Exams
    path('custom-admin/exams/', views.admin_exams, name='admin_exams'),
    path('custom-admin/exams/add/', views.admin_add_exam, name='admin_add_exam'),
    path('custom-admin/exams/<int:exam_id>/edit/', views.admin_edit_exam, name='admin_edit_exam'),
    path('custom-admin/exams/<int:exam_id>/delete/', views.admin_delete_exam, name='admin_delete_exam'),
    
    # Custom Admin - Questions
    path('custom-admin/exams/<int:exam_id>/questions/', views.admin_questions, name='admin_questions'),
    path('custom-admin/exams/<int:exam_id>/questions/add/', views.admin_add_question, name='admin_add_question'),
    path('custom-admin/questions/<int:question_id>/edit/', views.admin_edit_question, name='admin_edit_question'),
    path('custom-admin/questions/<int:question_id>/delete/', views.admin_delete_question, name='admin_delete_question'),
    
    # Custom Admin - Attempts
    path('custom-admin/attempts/', views.admin_attempts, name='admin_attempts'),
]
