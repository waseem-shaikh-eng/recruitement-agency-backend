from rest_framework import serializers
from .models import *


class SMTPSerializer(serializers.ModelSerializer):

    class Meta:
        model = SMTPServer
        exclude = ['id']


class SMSSerializer(serializers.ModelSerializer):

    class Meta:
        model = SMSServer
        exclude = ['id']


class SentEmailSerializer(serializers.ModelSerializer):
    resume = serializers.SlugRelatedField(slug_field="profileId", queryset=UserInformation.objects.all())

    class Meta:
        model = SentEmail
        exclude = ['id']


class SentSMSSerializer(serializers.ModelSerializer):
    resume = serializers.SlugRelatedField(slug_field="profileId", queryset=UserInformation.objects.all())

    class Meta:
        model = SentSMS
        exclude = ['id']
