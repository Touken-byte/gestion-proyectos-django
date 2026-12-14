# Sistema de Gestión de Proyectos

Aplicación web en Django para administrar proyectos, empleados, tareas y asignaciones.
Proyecto del Taller I (5to semestre).

## Características
- CRUD de empleados, proyectos y tareas
- Asignación de empleados a proyectos y tareas
- Interfaz con plantillas HTML
- Base de datos SQLite

## Modelos
`Employee`, `Project`, `Task`, `Assignment`, `ProjectEmployee`

## Instalación
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Tecnologías
Python 3.12, Django, SQLite, HTML/CSS
