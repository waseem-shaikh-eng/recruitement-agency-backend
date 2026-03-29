# routing.py
from django.urls import re_path
from .views import NotificationConsumer

websocket_urlpatterns = [
    re_path(r'api/notifications/$', NotificationConsumer.as_asgi()),
]
