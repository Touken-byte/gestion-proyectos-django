from django.urls import path
from django.contrib.auth.decorators import login_required
from . import api_views

app_name = 'api'

urlpatterns = [
    # API empleados
    path('employees/', login_required(api_views.api_employees), name='employees'),
    path('employees/<int:employee_id>/', login_required(api_views.api_employee_detail), name='employee_detail'),
    
    # API proyectos
    path('projects/', login_required(api_views.api_projects), name='projects'),
    
    # API tareas
    path('tasks/<int:task_id>/empleados/', login_required(api_views.api_task_employees), name='task_employees'),
    path('tasks/<int:task_id>/asignar-empleados/', login_required(api_views.api_assign_employees), name='assign_employees'),
]