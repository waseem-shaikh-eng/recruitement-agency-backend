from rest_framework.response import Response
from Authentication.serializers.SubscriptionSerializer import SubscriptionSerializer
from Authentication.models.subscription_model import Subscription
from rest_framework.viewsets import ReadOnlyModelViewSet


class SubscriptionView(ReadOnlyModelViewSet):
    queryset = Subscription.objects.all().order_by("duration")
    serializer_class = SubscriptionSerializer
