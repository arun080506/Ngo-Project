from django.urls import path
from . import views

urlpatterns = [
    path('login/donor/', views.donor_login, name='donor_login'),
    path('login/ngo/', views.ngo_login, name='ngo_login'),
    path('login/', views.ngo_login, name='login'),
    path('register/donor/', views.donor_register, name='donor_register'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
]
