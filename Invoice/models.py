import uuid
from django.db import models
from Authentication.models import User
from DocumentExtraction.models import UserInformation
from django.utils import timezone
from django.db.models.signals import pre_save
from django.dispatch import receiver
from .utils import unique_invoice_id


class Invoice(models.Model):
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    invoice_id = models.CharField(unique=True, max_length=255, blank=True)
    pricing = models.FloatField(default=0.10)
    purchased_by = models.ForeignKey(to=User, on_delete=models.SET_NULL, null=True, related_name='purchased_resume')
    resume = models.ForeignKey(to=UserInformation, on_delete=models.CASCADE, null=True, related_name='resumes')
    billing_date = models.DateTimeField(default=timezone.now)
    expiry = models.DateTimeField(default=timezone.now)

    # def __str__(self):
    #     return f"{self.purchased_by.first_name} purchased resume at {self.billing_date}"


@receiver(pre_save, sender=Invoice)
def pre_save_invoiceId(sender, instance, *args, **kwargs):
    if not instance.invoice_id:
        instance.invoice_id = unique_invoice_id(instance)


@receiver(pre_save, sender=Invoice)
def set_expiry_date(sender, instance, **kwargs):
    instance.expiry = timezone.now() + timezone.timedelta(days=7)
