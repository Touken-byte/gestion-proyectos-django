from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView, View
from django.urls import reverse_lazy
from django.http import HttpResponse, JsonResponse
from django.db import transaction
from django.contrib import messages
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
import csv
import logging
from datetime import datetime
import json

from .models import Project, Task, Employee, Assignment, ProjectEmployee

logger = logging.getLogger(__name__)

# ========== PROJECT VIEWS ==========

class ProjectListView(LoginRequiredMixin, ListView):
    model = Project
    template_name = 'projects/index.html'
    context_object_name = 'projects'
    paginate_by = 10

    def get_queryset(self):
        return Project.objects.prefetch_related(
            'task_set'
        ).all()

class ProjectCreateView(LoginRequiredMixin, CreateView):
    model = Project
    fields = ['name', 'description', 'status', 'start_date', 'expected_end_date']
    template_name = 'projects/create.html'
    success_url = reverse_lazy('projects:projects.index')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['employees'] = Employee.objects.order_by('name')
        return context

    def form_valid(self, form):
        # Verificar si ya existe un proyecto con el mismo nombre
        if Project.objects.filter(name=form.cleaned_data['name']).exists():
            form.add_error('name', 'Ya existe un proyecto con este nombre.')
            return self.form_invalid(form)

        response = super().form_valid(form)

        # Asignar líder del proyecto
        leader_id = self.request.POST.get('leader_id')
        if leader_id:
            ProjectEmployee.objects.create(
                project=self.object,
                employee_id=leader_id,
                role='leader'
            )

        # Asignar miembros del proyecto
        member_ids = self.request.POST.getlist('members')
        for member_id in member_ids:
            if member_id != leader_id:
                ProjectEmployee.objects.create(
                    project=self.object,
                    employee_id=member_id,
                    role='member'
                )

        messages.success(self.request, 'Proyecto creado exitosamente.')
        return response

class ProjectDetailView(LoginRequiredMixin, DetailView):
    model = Project
    template_name = 'projects/show.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['project'] = Project.objects.prefetch_related(
            'task_set'
        ).get(pk=self.object.pk)
        return context

class ProjectUpdateView(LoginRequiredMixin, UpdateView):
    model = Project
    fields = ['name', 'description', 'status', 'start_date', 'expected_end_date']
    template_name = 'projects/edit.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['employees'] = Employee.objects.order_by('name')
        return context

    def form_valid(self, form):
        response = super().form_valid(form)

        # Actualizar líder y miembros
        leader_id = self.request.POST.get('leader_id')
        member_ids = self.request.POST.getlist('members')

        # Eliminar todas las asignaciones actuales
        ProjectEmployee.objects.filter(project=self.object).delete()

        # Asignar nuevo líder
        if leader_id:
            ProjectEmployee.objects.create(
                project=self.object,
                employee_id=leader_id,
                role='leader'
            )

        # Asignar nuevos miembros
        for member_id in member_ids:
            if member_id != leader_id:
                ProjectEmployee.objects.create(
                    project=self.object,
                    employee_id=member_id,
                    role='member'
                )

        messages.success(self.request, 'Guardado exitosamente ✅')
        return response

class ProjectDeleteView(LoginRequiredMixin, DeleteView):
    model = Project
    success_url = reverse_lazy('projects:projects.index')
    template_name = 'projects/confirm_delete.html'

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Proyecto eliminado exitosamente')
        return super().delete(request, *args, **kwargs)

@login_required
def project_export_pdf(request, pk):
    # Implementar generación de PDF (requiere librería como reportlab o weasyprint)
    project = get_object_or_404(Project, pk=pk)
    # Placeholder para generación de PDF
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="proyecto_{project.id}.pdf"'
    # Aquí iría la lógica para generar el PDF
    return response

@login_required
def project_export_csv(request, pk):
    project = get_object_or_404(Project, pk=pk)
    
    leader = project.leader()
    members = project.members()
    member_names = ', '.join([member.name for member in members])
    total_tasks = project.task_set.count()
    completed_tasks = project.task_set.filter(status=Task.STATUS_COMPLETED).count()

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="proyecto_{project.id}.csv"'
    response.write(u'\ufeff')  # BOM para UTF-8

    writer = csv.writer(response)
    writer.writerow(['ID', 'Nombre', 'Descripción', 'Estado', 'Fecha Inicio', 'Fecha Fin Esperada', 'Líder', 'Miembros', 'Total Tareas', 'Tareas Completadas'])
    
    writer.writerow([
        project.id,
        project.name,
        project.description,
        project.status,
        project.start_date.strftime('%d/%m/%Y') if project.start_date else '',
        project.expected_end_date.strftime('%d/%m/%Y') if project.expected_end_date else '',
        leader.name if leader else '',
        member_names,
        total_tasks,
        completed_tasks
    ])

    return response

@login_required
def project_hierarchical_view(request):
    projects = Project.objects.prefetch_related('task_set').all()
    return render(request, 'projects/hierarchical.html', {'projects': projects})

@login_required
def task_create_for_project(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    tasks = project.task_set.all()
    employees = Employee.objects.all()
    return render(request, 'tasks/create.html', {
        'project': project,
        'tasks': tasks,
        'employees': employees
    })

# ========== TASK VIEWS ==========

class TaskListView(LoginRequiredMixin, ListView):
    model = Task
    template_name = 'tasks/index.html'
    context_object_name = 'tasks'
    paginate_by = 10

    def get_queryset(self):
        queryset = Task.objects.select_related('project').prefetch_related('employees')
        project_id = self.request.GET.get('project_id')
        if project_id:
            queryset = queryset.filter(project_id=project_id)
            self.request.session['current_project_filter'] = project_id
        else:
            if 'current_project_filter' in self.request.session:
                del self.request.session['current_project_filter']
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['projects'] = Project.objects.all()
        return context

@login_required
def task_create(request):
    if 'type' not in request.GET:
        return render(request, 'tasks/choose_type.html')

    task_type = request.GET.get('type')
    employees = Employee.objects.all()

    if task_type == 'task':
        projects = Project.objects.all()
        if not projects.exists():
            return render(request, 'tasks/no_projects.html')
        tasks = []
    elif task_type == 'subtask':
        tasks = Task.objects.filter(parent_task__isnull=True)
        projects = []
    else:
        return HttpResponse('Tipo no válido', status=404)

    return render(request, 'tasks/create.html', {
        'type': task_type,
        'project': None,
        'tasks': tasks,
        'employees': employees,
        'projects': projects
    })

@login_required
@transaction.atomic
def task_store(request):
    if request.method == 'POST':
        # Validación básica
        name = request.POST.get('name')
        description = request.POST.get('description')
        status = request.POST.get('status')
        parent_task_id = request.POST.get('parent_task_id')
        due_date = request.POST.get('due_date')
        employee_ids = request.POST.getlist('employee_ids')
        project_id = request.POST.get('project_id')

        # Validaciones
        if not name:
            messages.error(request, 'El nombre es requerido')
            return redirect('projects:tasks.create')

        if not parent_task_id and not project_id:
            messages.error(request, 'El proyecto es requerido para tareas principales')
            return redirect('projects:tasks.create')

        try:
            # Determinar project_id
            final_project_id = project_id
            parent_task = None
            
            if parent_task_id:
                parent_task = Task.objects.get(pk=parent_task_id)
                final_project_id = parent_task.project_id

            # Crear tarea
            task = Task.objects.create(
                name=name,
                description=description,
                status=status,
                project_id=final_project_id,
                parent_task_id=parent_task_id,
                due_date=due_date if due_date else None
            )

            # Asignar empleados
            if employee_ids:
                task.employees.set(employee_ids)

            # Log de la acción
            logger.info(f"Tarea creada por {request.user}")

            # Redirección con filtro de proyecto
            project_filter = request.session.get('current_project_filter')
            redirect_url = reverse_lazy('projects:tasks.index')
            if project_filter:
                redirect_url += f'?project_id={project_filter}'

            messages.success(request, 'Tarea creada correctamente')
            return redirect(redirect_url)

        except Exception as e:
            logger.error(f'Error al crear tarea: {e}')
            messages.error(request, 'No fue posible guardar la tarea. Revisa los campos indicados.')
            return redirect('projects:tasks.create')

class TaskDetailView(LoginRequiredMixin, DetailView):
    model = Task
    template_name = 'tasks/show.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['task'] = Task.objects.select_related('project').prefetch_related('employees', 'subtasks').get(pk=self.object.pk)
        return context

class TaskUpdateView(LoginRequiredMixin, UpdateView):
    model = Task
    fields = ['name', 'description', 'status', 'project', 'parent_task', 'due_date']
    template_name = 'tasks/edit.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['tasks'] = Task.objects.filter(project_id=self.object.project_id).exclude(id=self.object.id)
        context['employees'] = Employee.objects.all()
        context['projects'] = Project.objects.all()
        return context

    def form_valid(self, form):
        # Validar que no se complete tarea principal con subtareas pendientes
        if form.cleaned_data['status'] == Task.STATUS_COMPLETED and not form.cleaned_data['parent_task']:
            pending_subtasks = self.object.subtasks.exclude(status=Task.STATUS_COMPLETED).count()
            if pending_subtasks > 0:
                messages.error(self.request, f'No puedes marcar la tarea principal como completada porque tiene {pending_subtasks} subtarea(s) pendiente(s).')
                return self.form_invalid(form)

        response = super().form_valid(form)

        # Sincronizar empleados
        employee_ids = self.request.POST.getlist('employee_ids')
        if employee_ids:
            self.object.employees.set(employee_ids)
        else:
            self.object.employees.clear()

        # Log de la acción
        logger.info(f"Tarea actualizada por {self.request.user}")

        # Redirección con filtro
        project_filter = self.request.session.get('current_project_filter')
        redirect_url = reverse_lazy('projects:tasks.index')
        if project_filter:
            redirect_url += f'?project_id={project_filter}'

        messages.success(self.request, 'Tarea actualizada correctamente')
        return redirect(redirect_url)

class TaskDeleteView(LoginRequiredMixin, DeleteView):
    model = Task
    success_url = reverse_lazy('projects:tasks.index')
    template_name = 'tasks/confirm_delete.html'

    def delete(self, request, *args, **kwargs):
        # Log antes de eliminar
        logger.info(f"Tarea eliminada por {request.user}")
        messages.success(request, 'Tarea eliminada exitosamente')
        return super().delete(request, *args, **kwargs)

@login_required
def task_hierarchy(request):
    root_tasks = Task.objects.filter(parent_task__isnull=True).select_related('project').prefetch_related('subtasks', 'employees')
    projects = Project.objects.all()
    return render(request, 'tasks/hierarchy.html', {
        'root_tasks': root_tasks,
        'projects': projects
    })

@login_required
def task_advanced_tree(request):
    root_tasks = Task.objects.filter(parent_task__isnull=True).prefetch_related(
        'subtasks__employees', 'subtasks__subtasks', 'employees'
    )

    def calculate_progress(task):
        total = 1
        completed = 1 if task.status == Task.STATUS_COMPLETED else 0
        for subtask in task.subtasks.all():
            sub_total, sub_completed = calculate_progress(subtask)
            total += sub_total
            completed += sub_completed
        return total, completed

    progress_data = {}
    for task in root_tasks:
        total, completed = calculate_progress(task)
        progress = round((completed / total) * 100, 1) if total > 0 else 0
        progress_data[task.id] = progress

    return render(request, 'tasks/advanced.html', {
        'root_tasks': root_tasks,
        'progress_data': progress_data
    })

@login_required
def task_assign(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.method == 'POST':
        employee_id = request.POST.get('employee_id')
        if employee_id:
            task.employees.add(employee_id)
            messages.success(request, 'Empleado asignado correctamente')
    return redirect('projects:tasks.show', pk=pk)

@login_required
def task_unassign(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.method == 'POST':
        employee_id = request.POST.get('employee_id')
        if employee_id:
            task.employees.remove(employee_id)
            messages.success(request, 'Empleado desasignado correctamente')
    return redirect('projects:tasks.show', pk=pk)

@login_required
def task_update_status(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in [Task.STATUS_PENDING, Task.STATUS_IN_PROGRESS, Task.STATUS_COMPLETED]:
            # Validar subtareas pendientes
            if new_status == Task.STATUS_COMPLETED and task.subtasks.exclude(status=Task.STATUS_COMPLETED).exists():
                messages.error(request, 'No puedes marcar la tarea principal como completada si hay subtareas pendientes.')
            else:
                task.status = new_status
                task.save()
                messages.success(request, 'Estado de la tarea actualizado correctamente.')
    return redirect('projects:tasks.show', pk=pk)

# ========== EMPLOYEE VIEWS ==========

class EmployeeListView(LoginRequiredMixin, ListView):
    model = Employee
    template_name = 'employees/index.html'
    context_object_name = 'employees'

    def get_queryset(self):
        queryset = Employee.objects.prefetch_related('project_set', 'task_set')
        project_id = self.request.GET.get('project_id')
        if project_id:
            queryset = queryset.filter(project__id=project_id)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['projects'] = Project.objects.all()
        return context

class EmployeeCreateView(LoginRequiredMixin, CreateView):
    model = Employee
    fields = ['name', 'email', 'role', 'department']
    template_name = 'employees/create.html'
    success_url = reverse_lazy('projects:employees.index')

    def form_valid(self, form):
        employee = form.save(commit=False)
        employee.position = form.cleaned_data['role']  # Usar role como position
        employee.save()
        messages.success(self.request, 'Empleado creado exitosamente')
        return super().form_valid(form)

class EmployeeDetailView(LoginRequiredMixin, DetailView):
    model = Employee
    template_name = 'employees/show.html'

class EmployeeUpdateView(LoginRequiredMixin, UpdateView):
    model = Employee
    fields = ['name', 'email', 'role', 'department']
    template_name = 'employees/edit.html'
    success_url = reverse_lazy('projects:employees.index')

    def form_valid(self, form):
        employee = form.save(commit=False)
        employee.position = form.cleaned_data['role']  # Actualizar position también
        employee.save()
        messages.success(self.request, 'Empleado actualizado exitosamente')
        return super().form_valid(form)

class EmployeeDeleteView(LoginRequiredMixin, DeleteView):
    model = Employee
    success_url = reverse_lazy('projects:employees.index')
    template_name = 'employees/confirm_delete.html'

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Empleado eliminado exitosamente')
        return super().delete(request, *args, **kwargs)

# ========== REPORT VIEWS ==========

@login_required
def report_index(request):
    projects = Project.objects.all()
    employees = Employee.objects.all()
    return render(request, 'reports/index.html', {
        'projects': projects,
        'employees': employees
    })

@login_required
def report_pending_by_project(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    tasks = project.task_set.filter(status=Task.STATUS_PENDING).prefetch_related('employees')
    return render(request, 'reports/pending_by_project.html', {
        'project': project,
        'tasks': tasks
    })

@login_required
def report_pending_by_employee(request, employee_id):
    employee = get_object_or_404(Employee, pk=employee_id)
    tasks = employee.task_set.filter(status=Task.STATUS_PENDING).select_related('project')
    return render(request, 'reports/pending_by_employee.html', {
        'employee': employee,
        'tasks': tasks
    })

# ========== API VIEWS ==========

@login_required
def api_pending_by_project(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    tasks = project.task_set.filter(status=Task.STATUS_PENDING).prefetch_related('employees')
    
    tasks_data = []
    for task in tasks:
        tasks_data.append({
            'id': task.id,
            'name': task.name,
            'description': task.description,
            'due_date': task.due_date.strftime('%Y-%m-%d') if task.due_date else None,
            'assigned_employees': [emp.name for emp in task.employees.all()]
        })
    
    return JsonResponse({
        'project': project.name,
        'pending_tasks': tasks_data
    })

@login_required
def api_pending_by_employee(request, employee_id):
    employee = get_object_or_404(Employee, pk=employee_id)
    tasks = employee.task_set.filter(status=Task.STATUS_PENDING).select_related('project')
    
    tasks_data = []
    for task in tasks:
        tasks_data.append({
            'id': task.id,
            'name': task.name,
            'description': task.description,
            'project': task.project.name,
            'due_date': task.due_date.strftime('%Y-%m-%d') if task.due_date else None
        })
    
    return JsonResponse({
        'employee': employee.name,
        'pending_tasks': tasks_data
    })

# ========== REPORT EXPORT VIEWS ==========

@login_required
def report_export_projects(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="projects_export.csv"'
    response.write(u'\ufeff')  # BOM para UTF-8
    
    writer = csv.writer(response)
    writer.writerow(['ID', 'Nombre', 'Descripción', 'Estado', 'Fecha Inicio', 'Fecha Fin Esperada'])
    
    projects = Project.objects.all()
    for project in projects:
        writer.writerow([
            project.id,
            project.name,
            project.description,
            project.status,
            project.start_date.strftime('%d/%m/%Y') if project.start_date else '',
            project.expected_end_date.strftime('%d/%m/%Y') if project.expected_end_date else ''
        ])
    
    return response

@login_required
def report_export_tasks(request):
    project_id = request.GET.get('project_id')
    tasks = Task.objects.select_related('project')
    
    if project_id:
        tasks = tasks.filter(project_id=project_id)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="tasks_export.csv"'
    response.write(u'\ufeff')
    
    writer = csv.writer(response)
    writer.writerow(['ID', 'Nombre', 'Descripción', 'Estado', 'Proyecto', 'Fecha Límite'])
    
    for task in tasks:
        writer.writerow([
            task.id,
            task.name,
            task.description,
            task.status,
            task.project.name,
            task.due_date.strftime('%d/%m/%Y') if task.due_date else ''
        ])
    
    return response

@login_required
def report_export_employees(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="employees_export.csv"'
    response.write(u'\ufeff')
    
    writer = csv.writer(response)
    writer.writerow(['ID', 'Nombre', 'Email', 'Rol', 'Departamento', 'Posición'])
    
    employees = Employee.objects.all()
    for employee in employees:
        writer.writerow([
            employee.id,
            employee.name,
            employee.email,
            employee.role,
            employee.department,
            employee.position
        ])
    
    return response

@login_required
def report_export_pending_by_project(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    tasks = project.task_set.filter(status=Task.STATUS_PENDING).prefetch_related('employees')
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="pending_tasks_project_{project_id}.csv"'
    response.write(u'\ufeff')
    
    writer = csv.writer(response)
    writer.writerow(['ID', 'Nombre', 'Descripción', 'Estado', 'Proyecto', 'Fecha Límite', 'Asignados'])
    
    for task in tasks:
        assigned_names = ', '.join([emp.name for emp in task.employees.all()])
        writer.writerow([
            task.id,
            task.name,
            task.description,
            task.status,
            project.name,
            task.due_date.strftime('%d/%m/%Y') if task.due_date else '-',
            assigned_names
        ])
    
    return response

@login_required
def report_export_pending_by_employee(request, employee_id):
    employee = get_object_or_404(Employee, pk=employee_id)
    tasks = employee.task_set.filter(status=Task.STATUS_PENDING).select_related('project')
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="pending_tasks_employee_{employee_id}.csv"'
    response.write(u'\ufeff')
    
    writer = csv.writer(response)
    writer.writerow(['ID', 'Nombre Tarea', 'Proyecto', 'Estado', 'Fecha Límite'])
    
    for task in tasks:
        writer.writerow([
            task.id,
            task.name,
            task.project.name,
            task.status,
            task.due_date.strftime('%d/%m/%Y') if task.due_date else '-'
        ])
    
    return response

# ========== PDF EXPORT VIEWS (Placeholders) ==========

@login_required
def report_export_projects_pdf(request):
    # Placeholder para PDF de proyectos
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="projects_export.pdf"'
    # Aquí iría la lógica para generar PDF
    return response

@login_required
def report_export_tasks_pdf(request):
    # Placeholder para PDF de tareas
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="tasks_export.pdf"'
    return response

@login_required
def report_export_employees_pdf(request):
    # Placeholder para PDF de empleados
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="employees_export.pdf"'
    return response

@login_required
def report_export_pending_by_project_pdf(request, project_id):
    # Placeholder para PDF de tareas pendientes por proyecto
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="pending_tasks_project_{project_id}.pdf"'
    return response

@login_required
def report_export_pending_by_employee_pdf(request, employee_id):
    # Placeholder para PDF de tareas pendientes por empleado
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="pending_tasks_employee_{employee_id}.pdf"'
    return response

# ========== DASHBOARD & HOME VIEWS ==========

@login_required
def dashboard_index(request):
    projects = Project.objects.prefetch_related('task_set').all()
    
    status_filter = request.GET.get('status')
    if status_filter:
        projects = projects.filter(status=status_filter)
    
    return render(request, 'dashboard.html', {
        'projects': projects
    })

def home_index(request):
    return render(request, 'home.html')

# ========== AUTH & PROFILE VIEWS ==========
from django.contrib.auth.forms import UserChangeForm
from django.contrib.auth import logout

def register(request):
    # Placeholder para registro de usuarios
    return render(request, 'auth/register.html')

# Vistas de perfil simplificadas por ahora
@login_required
def profile_edit(request):
    return render(request, 'auth/profile.html')

@login_required  
def profile_update(request):
    # Lógica de actualización de perfil
    messages.success(request, 'Perfil actualizado exitosamente')
    return redirect('projects:profile.edit')

@login_required
def profile_delete(request):
    if request.method == 'POST':
        user = request.user
        logout(request)
        user.delete()
        messages.success(request, 'Tu cuenta ha sido eliminada exitosamente.')
        return redirect('projects:home.index')
    return render(request, 'auth/profile_confirm_delete.html')

# ========== TEST VIEWS ==========
@login_required
def test_index(request):
    return render(request, 'tests/index.html')

@login_required
def run_tests(request):
    # Placeholder para ejecutar tests
    try:
        return JsonResponse({
            'success': True,
            'output': 'Tests ejecutados exitosamente (placeholder)'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'output': str(e)
        })

# ========== DASHBOARD REDIRECT ==========
@login_required
def dashboard_redirect(request):
    return redirect('projects:projects.index')

# ========== DEVOPS ==========
@login_required
def devops_info(request):
    return render(request, 'devops/info.html')