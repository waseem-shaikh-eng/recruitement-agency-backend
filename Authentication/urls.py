from django.urls import path
from Authentication.controller.authentication_views import *
from django.contrib.auth import views as auth_views
from .form import PasswordReset

urlpatterns = [
    path('register', SignupAPI.as_view(), name="signup"),
    path('login', LogInPage.as_view(), name="login"),
    path('activate/<uidb64>/<token>', activate, name="activate"),
    path('resetPassword', auth_views.PasswordResetView.as_view(template_name='authentication/auth_user_pass.html',
                                                               email_template_name="Email/password_reset_template.html",
                                                               form_class=PasswordReset), name="recoverPassword"),
    path('resetPassword_sent', PasswordResetLink.as_view(), name="password_reset_done"),
    path('reset/<uidb64>/<token>',
         auth_views.PasswordResetConfirmView.as_view(template_name='authentication/new_password_setup.html',
                                                     success_url='/login'), name="password_reset_confirm"),
    path('resetPassword_Completed', auth_views.PasswordResetCompleteView.as_view(),
         name="authentication/password_reset_complete"),
]
