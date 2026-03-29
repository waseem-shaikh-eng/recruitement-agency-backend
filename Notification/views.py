from channels.generic.websocket import AsyncWebsocketConsumer
import json
from .models import Notification


class NotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        user = self.scope["user"]
        self.group_name = None
        print(user)
        if user.is_anonymous:
            await self.close()
        else:
            self.group_name = f"user_{str(user.uid)}"
            await self.channel_layer.group_add(self.group_name, self.channel_name)
            await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def send_notification(self, event):
        #Notification.objects.create(notification_type="send_notification", message=event, status="S")
        await self.send(text_data=json.dumps({
                "type": "send_notification",
                "message": event.get("message"),
                "profileId": str(event.get("profileId")),
                "job_id": str(event.get("job_id")),
                "timestamp": event.get("timestamp")
            }))
