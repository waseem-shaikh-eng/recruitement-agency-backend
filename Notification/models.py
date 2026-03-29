import uuid

from django.db import models


STATUS = [
    ("R", "READ"),
    ("S", "SENT"),
    ("O", "OPEN"),
]

class Notification(models.Model):
    uid = models.UUIDField(default=uuid.uuid4, editable=False)
    notification_type = models.CharField(max_length=50)
    message = models.JSONField()
    status = models.CharField(max_length=2, choices=STATUS)

    def __str__(self):
        return self.notification_type
