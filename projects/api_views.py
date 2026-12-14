from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
import json
from .models import Project, Employee, Task

@login_required
def api_employees(request):
    employees = Employee.objects.all().values('id', 'name', 'role')
    return JsonResponse(list(employees), safe=False)

@login_required
def api_employee_detail(request, employee_id):
    try:
        employee = Employee.objects.get(id=employee_id)
        data = {
            'id': employee.id,
            'name': employee.name,
            'email': employee.email,
            'role': employee.role,
            'position': employee.position,
            'department': employee.department
        }
        return JsonResponse(data)
    except Employee.DoesNotExist:
        return JsonResponse({'error': 'Empleado no encontrado'}, status=404)

@login_required
def api_projects(request):
    projects = Project.objects.all().values('id', 'name')
    return JsonResponse(list(projects), safe=False)

@login_required
def api_task_employees(request, task_id):
    try:
        task = Task.objects.get(id=task_id)
        empleados = Employee.objects.all().values('id', 'name', 'role')
        asignados = list(task.employees.values_list('id', flat=True))
        
        return JsonResponse({
            'empleados': list(empleados),
            'asignados': asignados
        })
    except Task.DoesNotExist:
        return JsonResponse({'error': 'Tarea no encontrada'}, status=404)

@csrf_exempt
@login_required
def api_assign_employees(request, task_id):
    if request.method == 'POST':
        try:
            task = Task.objects.get(id=task_id)
            data = json.loads(request.body)
            empleados_ids = data.get('empleados', [])
            
            task.employees.set(empleados_ids)
            
            return JsonResponse({'message': 'Asignaciones actualizadas correctamente'})
        except Task.DoesNotExist:
            return JsonResponse({'error': 'Tarea no encontrada'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    
    return JsonResponse({'error': 'Método no permitido'}, status=405)