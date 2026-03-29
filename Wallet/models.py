import uuid
from django.db import models
from django.utils import timezone
from django.db.models.signals import post_migrate
from django.dispatch import receiver


class BaseModel(models.Model):
    uid = models.UUIDField(default=uuid.uuid4)
    created_by = models.ForeignKey("Authentication.User", on_delete=models.SET_NULL, null=True, related_name="%(app_label)s_%(class)s")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        abstract = True

class Wallet(BaseModel):
    wallet_id = models.CharField(max_length=255)
    feedback_coin = models.FloatField(default=0.0)
    purchased_coin = models.FloatField(default=0.0)
    earned_coin = models.FloatField(default=0.0)
    usd_wallet = models.FloatField(default=0.0)
    current_balance = models.FloatField(default=0.0)
    expense = models.FloatField(default=0.0)
    user = models.OneToOneField("Authentication.User", on_delete=models.SET_NULL, null=True, related_name="tat_wallet")

    def __str__(self):
        return self.wallet_id

    def get_total_tats(self):
        return self.feedback_coin + self.purchased_coin + self.earned_coin


class TTTWallet(BaseModel):
    wallet_id = models.CharField(max_length=255)
    user = models.OneToOneField("Authentication.User", on_delete=models.SET_NULL, null=True, related_name="ttt_wallet")
    balance = models.FloatField(default=0.0)


    def __str__(self):
        return self.wallet_id



class TatMarket(models.Model):
    title = models.CharField(max_length=50)
    description = models.TextField()
    price = models.FloatField()
    talent_token = models.IntegerField()
    token_bonus = models.IntegerField()
    discount = models.IntegerField()

    def __str__(self):
        return self.title
