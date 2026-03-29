from django.db import models

from Authentication.models.models import User
from Authentication.models.subscription_model import Subscription
from Wallet.models import TatMarket


class SubscriptionInvoice(models.Model):
    session_id = models.CharField(max_length=255)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    subscription = models.ForeignKey(Subscription, on_delete=models.SET_NULL, null=True)
    status = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.full_name()} {self.subscription.name} {self.session_id}"

class TatCoinInvoice(models.Model):
    session_id = models.CharField(max_length=255)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    tat = models.ForeignKey(TatMarket, on_delete=models.SET_NULL, null=True)
    status = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.full_name()} {self.subscription.name} {self.session_id}"


class JobInvoice(models.Model):
    session_id = models.CharField(max_length=255)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    preferred_slot = models.ForeignKey(TatMarket, on_delete=models.SET_NULL, null=True)
    status = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.full_name()} {self.subscription.name} {self.session_id}"
