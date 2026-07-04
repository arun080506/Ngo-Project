from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import DonorRegistrationForm, NGOStaffRegistrationForm, CustomLoginForm, ProfileUpdateForm
from .models import CustomUser


def donor_login(request):
    """Donor login page"""
    if request.user.is_authenticated:
        return redirect('donor_dashboard')
    
    if request.method == 'POST':
        form = CustomLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if user.role == 'donor' or user.is_superuser:
                login(request, user)
                return redirect('donor_dashboard')
            else:
                messages.error(request, 'This login is for donors only. Please use the NGO staff login.')
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = CustomLoginForm()
    
    return render(request, 'accounts/donor_login.html', {'form': form})


def ngo_login(request):
    """NGO Staff login page"""
    if request.user.is_authenticated:
        if request.user.role != 'donor':
            return redirect('ngo_dashboard')
    
    if request.method == 'POST':
        form = CustomLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if user.role != 'donor' or user.is_superuser:
                login(request, user)
                return redirect('ngo_dashboard')
            else:
                messages.error(request, 'This login is for NGO staff only. Please use the Donor login.')
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = CustomLoginForm()
    
    return render(request, 'accounts/ngo_login.html', {'form': form})


def donor_register(request):
    """Donor registration"""
    if request.method == 'POST':
        form = DonorRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome {user.first_name}! Your donor account has been created.')
            return redirect('donor_dashboard')
    else:
        form = DonorRegistrationForm()
    
    return render(request, 'accounts/donor_register.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('home')


@login_required
def profile_view(request):
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')
    else:
        form = ProfileUpdateForm(instance=request.user)
    
    return render(request, 'accounts/profile.html', {'form': form})
