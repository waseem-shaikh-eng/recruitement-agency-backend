from django.contrib import admin
from .models import SubscriptionInvoice



@admin.register(SubscriptionInvoice)
class SubscriptionInvoiceAdmin(admin.ModelAdmin):
    list_display = ["session_id", "user", "subscription"]
