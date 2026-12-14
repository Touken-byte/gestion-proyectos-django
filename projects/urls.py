from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .views_auth import *

app_name = 'projects'

urlpatterns = [
    # ========== RUTAS PÚBLICAS ==========
    path('', views.home_index, name='home.index'),
    
    # ========== AUTENTICACIÓN ==========
    path('register/', register_view, name='register'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    
    # Password Reset
    path('password-reset/', password_reset_view, name='password.request'),
    path('password-reset/done/', 
         auth_views.PasswordResetDoneView.as_view(template_name='auth/password-reset-sent.html'), 
         name='password.email'),
    path('reset/<uidb64>/<token>/', 
         auth_views.PasswordResetConfirmView.as_view(template_name='auth/reset-password.html'), 
         name='password.reset'),
    path('reset/done/', 
         auth_views.PasswordResetCompleteView.as_view(template_name='auth/password-reset-success.html'), 
         name='password.store'),
    
    # Email Verification
    path('verify-email/', 
         EmailVerificationPromptController.as_view(), 
         name='verification.notice'),
    path('verify-email/<int:id>/<str:hash>/', 
         VerifyEmailController.as_view(), 
         name='verification.verify'),
    
    # Password Confirmation
    path('confirm-password/', 
         confirm_password_view, 
         name='password.confirm'),
    
    # ========== RUTAS PROTEGIDAS ==========
    # Dashboard
    path('dashboard/', views.dashboard_redirect, name='dashboard'),
    
    # Profile
    path('profile/', views.profile_edit, name='profile.edit'),
    path('profile/update/', views.profile_update, name='profile.update'),
    path('profile/delete/', views.profile_delete, name='profile.destroy'),
    
    # Password Change
    path('password/update/', password_change_view, name='password.update'),
    
    # Email Verification Notification
    path('email/verification-notification/', 
         EmailVerificationNotificationController.as_view(), 
         name='verification.send'),
    
    # ========== PROJECTS ==========
    path('projects/', views.ProjectListView.as_view(), name='projects.index'),
    path('projects/create/', views.ProjectCreateView.as_view(), name='projects.create'),
    path('projects/<int:pk>/', views.ProjectDetailView.as_view(), name='projects.show'),
    path('projects/<int:pk>/edit/', views.ProjectUpdateView.as_view(), name='projects.edit'),
    path('projects/<int:pk>/delete/', views.ProjectDeleteView.as_view(), name='projects.destroy'),
    
    # ========== TASKS ==========
     path('tasks/', views.TaskListView.as_view(), name='tasks.index'),
     path('tasks/create/', views.task_create, name='tasks.create'),
     path('tasks/<int:pk>/', views.TaskDetailView.as_view(), name='tasks.show'),
     path('tasks/<int:pk>/edit/', views.TaskUpdateView.as_view(), name='tasks.edit'),
     path('tasks/<int:pk>/delete/', views.TaskDeleteView.as_view(), name='tasks.destroy'),
     path('tasks/hierarchy/', views.task_hierarchy, name='tasks.hierarchy'),
     path('tasks/advanced-tree/', views.task_advanced_tree, name='tasks.advanced_tree'),
    
    # ========== EMPLOYEES ==========
    path('employees/', views.EmployeeListView.as_view(), name='employees.index'),
    path('employees/create/', views.EmployeeCreateView.as_view(), name='employees.create'),
    path('employees/<int:pk>/', views.EmployeeDetailView.as_view(), name='employees.show'),
    path('employees/<int:pk>/edit/', views.EmployeeUpdateView.as_view(), name='employees.edit'),
    path('employees/<int:pk>/delete/', views.EmployeeDeleteView.as_view(), name='employees.destroy'),
    
    # ========== REPORTS ==========
    path('reports/', views.report_index, name='reports.index'),
    path('reports/pending-by-project/<int:project_id>/', views.report_pending_by_project, name='reports.pendingByProject'),
    path('reports/pending-by-employee/<int:employee_id>/', views.report_pending_by_employee, name='reports.pendingByEmployee'),
    
    # Reports - API JSON
    path('reports/api/pending-by-project/<int:project_id>/', views.api_pending_by_project, name='reports.api.pendingByProject'),
    path('reports/api/pending-by-employee/<int:employee_id>/', views.api_pending_by_employee, name='reports.api.pendingByEmployee'),
    
    # Reports - Exportación CSV
    path('reports/export/projects/', views.report_export_projects, name='reports.export.projects'),
    path('reports/export/tasks/', views.report_export_tasks, name='reports.export.tasks'),
    path('reports/export/employees/', views.report_export_employees, name='reports.export.employees'),
    path('reports/export/pending-project/<int:project_id>/', views.report_export_pending_by_project, name='reports.export.pendingByProject'),
    path('reports/export/pending-employee/<int:employee_id>/', views.report_export_pending_by_employee, name='reports.export.pendingByEmployee'),
    
    # Reports - Exportación PDF
    path('reports/export/projects/pdf/', views.report_export_projects_pdf, name='reports.export.projects.pdf'),
    path('reports/export/tasks/pdf/', views.report_export_tasks_pdf, name='reports.export.tasks.pdf'),
    path('reports/export/employees/pdf/', views.report_export_employees_pdf, name='reports.export.employees.pdf'),
    path('reports/export/pending-project/<int:project_id>/pdf/', views.report_export_pending_by_project_pdf, name='reports.export.pendingByProject.pdf'),
    path('reports/export/pending-employee/<int:employee_id>/pdf/', views.report_export_pending_by_employee_pdf, name='reports.export.pendingByEmployee.pdf'),
]