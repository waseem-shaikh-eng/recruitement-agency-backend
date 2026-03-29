from django.contrib import admin
from .models import *


# Register your models here.


@admin.register(SMTPServer)
class SMTPServerAdmin(admin.ModelAdmin):
    list_display = ['api_provider', 'user', 'host', 'port']


@admin.register(SMSServer)
class SMSServerAdmin(admin.ModelAdmin):
    list_display = ['api_provider', 'user', 'sid', 'token', 'phone']


@admin.register(SentEmail)
class SentEmailAdmin(admin.ModelAdmin):
    list_display = ['user', 'to', 'resume']


@admin.register(SentSMS)
class SentSMSAdmin(admin.ModelAdmin):
    list_display = ['user', 'to', 'resume']
