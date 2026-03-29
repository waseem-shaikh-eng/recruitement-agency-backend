from rest_framework import serializers
from .models import Invoice
from DocumentExtraction.Serializers import ResumeSerializer, ResumeInvoiceSerializer, PublicResumeSerializer, \
    UploadResumeSerializer
from Authentication.models import User
from DocumentExtraction.models import UserInformation


class InvoiceSerializer(serializers.ModelSerializer):
    purchased_by = serializers.SlugRelatedField(slug_field="uid", queryset=User.objects.all())
    resume = serializers.SlugRelatedField(slug_field="profileId", queryset=UserInformation.objects.all())
    wallet = serializers.ChoiceField(choices=[
        ("feedback_coin", "feedback_coin"),
        ("purchased_coin", "purchased_coin"),
        ("earned_coin", "earned_coin"),
        ("current_balance", "current_balance")
    ], write_only=True)

    class Meta:
        model = Invoice
        exclude = ['id']
        extra_kwargs = {
            'invoice_id': {'required': False}
        }

    def create(self, validated_data):
        validated_data.pop("wallet")
        return super().create(validated_data)


class InvoiceListSerializer(serializers.ModelSerializer):
    resume = UploadResumeSerializer()
    purchased_by = serializers.SlugRelatedField(slug_field="uid", queryset=User.objects.all())

    class Meta:
        model = Invoice
        exclude = ['id']


class GetAllInvoice(serializers.ModelSerializer):
    purchased_by = serializers.SlugRelatedField(slug_field='uid', queryset=User.objects.all())
    resume = serializers.SlugRelatedField(slug_field='profileId', queryset=UserInformation.objects.all())

    class Meta:
        model = Invoice
        exclude = ['id']


class DetailSerializer(serializers.Serializer):
    day = serializers.DateTimeField()
    total = serializers.FloatField(allow_null=True)
