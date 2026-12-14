from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm, PasswordChangeForm, SetPasswordForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import View, TemplateView
from django.urls import reverse_lazy
from django.contrib.auth.views import (
    PasswordResetView, PasswordResetDoneView, PasswordResetConfirmView, 
    PasswordResetCompleteView, PasswordChangeView
)
from django.utils.decorators import method_decorator
from django.http import JsonResponse
import json

# ========== VISTAS DE AUTENTICACIÓN ==========

class AuthenticatedSessionController(View):
    """Equivalente a AuthenticatedSessionController de Laravel"""
    
    def get(self, request):
        """Display the login view."""
        if request.user.is_authenticated:
            return redirect('projects:dashboard')
        form = AuthenticationForm()
        return render(request, 'auth/login.html', {'form': form})
    
    def post(self, request):
        """Handle an incoming authentication request."""
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, 'Inicio de sesión exitoso.')
            
            # Redirect to intended page or dashboard
            next_url = request.GET.get('next', reverse_lazy('projects:dashboard'))
            return redirect(next_url)
        else:
            messages.error(request, 'Credenciales inválidas.')
            return render(request, 'auth/login.html', {'form': form})
    
    def destroy(self, request):
        """Destroy an authenticated session."""
        logout(request)
        messages.success(request, 'Sesión cerrada exitosamente.')
        return redirect('projects:home.index')

class ConfirmablePasswordController(View):
    """Equivalente a ConfirmablePasswordController de Laravel"""
    
    @method_decorator(login_required)
    def get(self, request):
        """Show the confirm password view."""
        return render(request, 'auth/confirm-password.html')
    
    @method_decorator(login_required)
    def post(self, request):
        """Confirm the user's password."""
        password = request.POST.get('password')
        user = request.user
        
        if user.check_password(password):
            request.session['password_confirmed_at'] = timezone.now().timestamp()
            messages.success(request, 'Contraseña confirmada exitosamente.')
            return redirect('projects:dashboard')
        else:
            messages.error(request, 'La contraseña es incorrecta.')
            return render(request, 'auth/confirm-password.html')

class EmailVerificationNotificationController(View):
    """Equivalente a EmailVerificationNotificationController de Laravel"""
    
    @method_decorator(login_required)
    def post(self, request):
        """Send a new email verification notification."""
        # En Django, la verificación de email no está incluida por defecto
        # Esta es una implementación básica
        if request.user.is_authenticated:
            # Aquí iría la lógica para enviar email de verificación
            messages.success(request, 'Enlace de verificación enviado a tu correo.')
            return redirect('projects:profile.edit')
        return redirect('projects:login')

class EmailVerificationPromptController(View):
    """Equivalente a EmailVerificationPromptController de Laravel"""
    
    @method_decorator(login_required)
    def get(self, request):
        """Display the email verification prompt."""
        # En Django básico, asumimos que el email está verificado
        # En una implementación real, verificarías request.user.email_verified
        return render(request, 'auth/verify-email.html')

class NewPasswordController(View):
    """Equivalente a NewPasswordController de Laravel"""
    
    def get(self, request, token=None):
        """Display the password reset view."""
        if token:
            return render(request, 'auth/reset-password.html', {'token': token})
        return render(request, 'auth/reset-password.html')
    
    def post(self, request, token=None):
        """Handle an incoming new password request."""
        # Esta es una implementación simplificada
        # En producción usarías las vistas built-in de Django
        password = request.POST.get('password')
        password_confirmation = request.POST.get('password_confirmation')
        
        if password != password_confirmation:
            messages.error(request, 'Las contraseñas no coinciden.')
            return render(request, 'auth/reset-password.html')
        
        # Aquí iría la lógica para resetear la contraseña
        messages.success(request, 'Contraseña restablecida exitosamente.')
        return redirect('projects:login')

class PasswordController(View):
    """Equivalente a PasswordController de Laravel"""
    
    @method_decorator(login_required)
    def post(self, request):
        """Update the user's password."""
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Contraseña actualizada exitosamente.')
            return redirect('projects:profile.edit')
        else:
            for error in form.errors.values():
                messages.error(request, error)
            return redirect('projects:profile.edit')

class PasswordResetLinkController(View):
    """Equivalente a PasswordResetLinkController de Laravel"""
    
    def get(self, request):
        """Display the password reset link request view."""
        return render(request, 'auth/forgot-password.html')
    
    def post(self, request):
        """Handle an incoming password reset link request."""
        email = request.POST.get('email')
        # Aquí iría la lógica para enviar el enlace de reset
        messages.success(request, 'Se ha enviado un enlace de restablecimiento a tu correo.')
        return render(request, 'auth/forgot-password.html')

class RegisteredUserController(View):
    """Equivalente a RegisteredUserController de Laravel"""
    
    def get(self, request):
        """Display the registration view."""
        if request.user.is_authenticated:
            return redirect('projects:dashboard')
        form = UserCreationForm()
        return render(request, 'auth/register.html', {'form': form})
    
    def post(self, request):
        """Handle an incoming registration request."""
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registro exitoso. ¡Bienvenido!')
            return redirect('projects:dashboard')
        else:
            for error in form.errors.values():
                messages.error(request, error)
            return render(request, 'auth/register.html', {'form': form})

class VerifyEmailController(View):
    """Equivalente a VerifyEmailController de Laravel"""
    
    @method_decorator(login_required)
    def get(self, request, id=None, hash=None):
        """Mark the authenticated user's email address as verified."""
        # En Django básico, no hay verificación de email por defecto
        # Esta es una implementación placeholder
        messages.success(request, 'Email verificado exitosamente.')
        return redirect('projects:dashboard')

# ========== VISTAS COMPATIBILIDAD (para mantener las rutas existentes) ==========

def login_view(request):
    """Vista función para login"""
    controller = AuthenticatedSessionController()
    if request.method == 'GET':
        return controller.get(request)
    return controller.post(request)

def logout_view(request):
    """Vista función para logout"""
    controller = AuthenticatedSessionController()
    return controller.destroy(request)

def register_view(request):
    """Vista función para registro"""
    controller = RegisteredUserController()
    if request.method == 'GET':
        return controller.get(request)
    return controller.post(request)

def password_reset_view(request):
    """Vista función para reset de contraseña"""
    controller = PasswordResetLinkController()
    if request.method == 'GET':
        return controller.get(request)
    return controller.post(request)

@login_required
def password_change_view(request):
    """Vista función para cambio de contraseña"""
    controller = PasswordController()
    return controller.post(request)

@login_required
def confirm_password_view(request):
    """Vista función para confirmar contraseña"""
    controller = ConfirmablePasswordController()
    if request.method == 'GET':
        return controller.get(request)
    return controller.post(request)