from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone

class User(AbstractUser):
    """
    User model based on Laravel's users table migration
    """
    # Estos campos ya vienen en AbstractUser: username, email, password, etc.
    # Solo necesitamos asegurarnos de que coincidan con Laravel
    
    def __str__(self):
        return self.email

class Employee(models.Model):
    """
    Employee model consolidating all migrations related to employees
    """
    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)  # From add_email migration
    position = models.CharField(max_length=255)
    role = models.CharField(max_length=100, null=True, blank=True)  # From add_role migration
    department = models.CharField(max_length=255, null=True, blank=True)  # From add_role migration
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.name
    
    def tasks(self):
        return self.task_set.all()
    
    def projects(self):
        return self.project_set.all()
    
    def leading_projects(self):
        return self.projects.filter(projectemployee__role='leader')
    
    def member_projects(self):
        return self.projects.filter(projectemployee__role='member')

class Project(models.Model):
    """
    Project model consolidating all migrations related to projects
    """
    STATUS_CHOICES = [
        ('planning', 'Planning'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    name = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planning')  # From add_status migration
    start_date = models.DateField(null=True, blank=True)  # From original and add_dates migrations
    expected_end_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)  # From add_dates migration
    
    employees = models.ManyToManyField(
        Employee, 
        through='ProjectEmployee',
        related_name='projects'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.name
    
    def tasks(self):
        return self.task_set.all()
    
    def main_tasks(self):
        return self.tasks().filter(parent_task__isnull=True)
    
    def leader(self):
        try:
            return self.employees.get(projectemployee__role='leader')
        except Employee.DoesNotExist:
            return None
    
    def members(self):
        return self.employees.filter(projectemployee__role='member')

class Task(models.Model):
    """
    Task model based on Laravel's tasks table migration
    """
    STATUS_PENDING = 'pending'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_COMPLETED = 'completed'
    
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_COMPLETED, 'Completed'),
    ]
    
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    parent_task = models.ForeignKey(
        'self', 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        related_name='subtasks'
    )
    name = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    due_date = models.DateField(null=True, blank=True)
    
    employees = models.ManyToManyField(
        Employee,
        through='Assignment',
        related_name='tasks'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['project']),
            models.Index(fields=['parent_task']),
        ]
    
    def __str__(self):
        return self.name
    
    def mark_completed(self):
        self.status = self.STATUS_COMPLETED
        self.save()
        
        # Si tiene tarea padre, actualizar si todas sus subtareas están completas
        if self.parent_task:
            all_completed = not self.parent_task.subtasks.exclude(status=self.STATUS_COMPLETED).exists()
            if all_completed:
                self.parent_task.mark_completed()
    
    def all_subtasks(self):
        """Retorna todas las subtareas recursivamente"""
        subtasks = list(self.subtasks.all())
        for subtask in self.subtasks.all():
            subtasks.extend(subtask.all_subtasks())
        return subtasks

class Assignment(models.Model):
    """
    Assignment model based on Laravel's assignments table migration
    """
    task = models.ForeignKey(Task, on_delete=models.CASCADE)
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    assigned_at = models.DateTimeField(default=timezone.now)  # From Laravel migration
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['task', 'employee']
    
    def __str__(self):
        return f"{self.employee.name} - {self.task.name}"

class ProjectEmployee(models.Model):
    """
    ProjectEmployee model for the many-to-many relationship between projects and employees
    Based on Laravel's employee_project table migration
    """
    ROLE_CHOICES = [
        ('leader', 'Leader'),
        ('member', 'Member'),
    ]
    
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='member')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['project', 'employee']
    
    def __str__(self):
        return f"{self.employee.name} - {self.project.name} ({self.role})"