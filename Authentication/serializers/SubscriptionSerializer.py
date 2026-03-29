from rest_framework import serializers
from Authentication.models import subscription_model


class SubscriptionSerializer(serializers.ModelSerializer):

    class Meta:
        model = subscription_model.Subscription
        fields = "__all__"


class ActiveSubscriptionSerializer(serializers.ModelSerializer):

    class Meta:
        model = subscription_model.ActiveSubscription
        exclude = ["id"]
