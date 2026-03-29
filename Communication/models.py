from django.db import models
from Authentication.models import User
from DocumentExtraction.models import UserInformation
from Job.models import JobTemplate
import uuid
from django.utils import timezone

EmailProvider = [
    ("Sendgrid", "Sendgrid"),
    ("Sendinblue", "Sendinblue"),
]

SMSProvider = [
    ("twilio", "Twilio"),
    ("plivo", "Plivo")
]


class SMTPServer(models.Model):
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    name = models.CharField(max_length=100)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='smtp_service')
    api_provider = models.CharField(max_length=100, choices=EmailProvider)
    host = models.CharField(max_length=255)
    port = models.IntegerField(default=587)
    username = models.EmailField()
    password = models.CharField(max_length=32)

    def __str__(self):
        return f"{self.name}"


class SMSServer(models.Model):
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    name = models.CharField(max_length=100)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='sms_service')
    api_provider = models.CharField(max_length=100, choices=SMSProvider)
    sid = models.CharField(max_length=255)
    token = models.CharField(max_length=255)
    phone = models.CharField(max_length=14)

    def __str__(self):
        return f"{self.name}"


class SentEmail(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='sent_email')
    subject = models.CharField(max_length=250)
    body = models.TextField()
    to = models.EmailField()
    resume = models.ForeignKey(UserInformation, on_delete=models.SET_NULL, null=True)
    sent_on = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.user.full_name()} sent email to {self.resume.full_name()}"


class SentSMS(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='sent_sms')
    to = models.CharField(max_length=15)
    body = models.TextField()
    resume = models.ForeignKey(UserInformation, on_delete=models.SET_NULL, null=True)
    sent_on = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.user.full_name()} sent sms to {self.resume.full_name()}"
