from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from .models import CustomUser
from .forms import CustomUserCreationForm, CustomUserChangeForm
from django.contrib.auth import logout

class UserListView(LoginRequiredMixin, ListView):
    """
    Displays a list of all users.
    Requires user to be logged in.
    """
    model = CustomUser
    template_name = 'users/user_list.html'
    context_object_name = 'users'

class UserDetailView(LoginRequiredMixin, DetailView):
    """
    Displays the details of a single user.
    Requires user to be logged in.
    """
    model = CustomUser
    template_name = 'users/user_detail.html'
    context_object_name = 'user'

class UserCreateView(LoginRequiredMixin, CreateView):
    """
    Handles the creation of a new user.
    Only logged-in users can create new accounts.
    """
    model = CustomUser
    form_class = CustomUserCreationForm
    template_name = 'users/user_form.html'
    success_url = reverse_lazy('users:user-list')

class UserUpdateView(LoginRequiredMixin, UpdateView):
    """
    Handles the updating of an existing user.
    Requires user to be logged in.
    """
    model = CustomUser
    form_class = CustomUserChangeForm
    template_name = 'users/user_form.html'
    success_url = reverse_lazy('users:user-list')

class UserDeleteView(LoginRequiredMixin, DeleteView):
    """
    Handles the deletion of a user.
    Requires user to be logged in.
    """
    model = CustomUser
    template_name = 'users/user_confirm_delete.html'
    success_url = reverse_lazy('users:user-list')

def logout_view(request):
    """
    Logs the user out and redirects to the login page.
    Handles GET requests for logout.
    """
    logout(request)
    return redirect('users:login')