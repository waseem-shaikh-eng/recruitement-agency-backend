from django.db import models
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.utils import timezone

from .models import User
from datetime import timedelta


DURATION_DAYS = {
    "D": 1,
    "W": 7,
    "F": 15,
    "M": 30,
    "Q": 90,
    "Y": 365
}

class Subscription(models.Model):
    name = models.CharField(max_length=100)
    amount = models.FloatField(default=0.0)
    small_description = models.CharField(max_length=150)
    description = models.TextField()
    duration = models.IntegerField(default=1)
    duration_type = models.CharField(max_length=1, choices=[("D", "Days"), ("W", "Week"), ("F", "Fortnight"), ("M", "Month"), ("Q", "Quarter"), ("Y", "Year")])

    def __str__(self):
        return self.name

    def dict(self):
        return {
            "name": self.name,
            "plan": f"{self.amount} for {self.duration}/{self.duration_type}"
        }


class ActiveSubscription(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="plan")
    subscription = models.ForeignKey('Subscription', on_delete=models.SET_NULL, null=True)
    started = models.DateTimeField(default=timezone.now)
    updated = models.DateTimeField(auto_now=True)
    expire_date = models.DateTimeField(blank=True, null=True)
    is_active = models.BooleanField(default=False)
    next_subscription = models.ForeignKey(
        'Subscription',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="queued_plan"
    )

    def save(self, *args, **kwargs):
        if self.subscription:
            if not self.started:
                self.started = timezone.now()
            self.expire_date = self.started + timedelta(days = DURATION_DAYS[self.subscription.duration_type])
            return super().save(*args, **kwargs)

    @classmethod
    def get_user_plan(cls, user):
        sub = cls.objects.filter(user=user, is_active=True).first()
        if not sub:
            return None
        if sub.expire_date and timezone.now() > sub.expire_date:
            # If expired → move queued subscription to active
            if sub.next_subscription:
                sub.subscription = sub.next_subscription
                sub.next_subscription = None
                sub.started = timezone.now()
                sub.expire_date = sub.started + timedelta(days=DURATION_DAYS[sub.subscription.duration_type])
                sub.save()
            else:
                sub.is_active = False
                sub.save()
        return sub


@receiver(post_save, sender=User)
def subscription_setup(instance, **kwargs):
    subsc = None
    for subscription in Subscription.objects.all():
        if subscription.amount == 0:
            subsc = subscription
    if not ActiveSubscription.objects.filter(user=instance, is_active=True):
        subscription = ActiveSubscription(user=instance, subscription=subsc, is_active=True)
        subscription.save()
