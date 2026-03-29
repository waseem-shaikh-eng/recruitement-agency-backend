from Authentication.models.subscription_model import Subscription, ActiveSubscription
from django.contrib import admin
from django_summernote.admin import SummernoteModelAdmin


@admin.register(Subscription)
class SubscriptionView(SummernoteModelAdmin):
    list_display = ["name", "amount", "small_description", "duration", "duration_type"]


@admin.register(ActiveSubscription)
class SubscriptionView(SummernoteModelAdmin):
    list_display = ["user", "subscription", "started", "updated", "expire_date"]
