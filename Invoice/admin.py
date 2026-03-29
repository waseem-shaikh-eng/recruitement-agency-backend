from django.contrib import admin
from .models import *


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ['invoice_id', 'purchased_by', 'pricing']
