from .models import *
from rest_framework import serializers
from Authentication.serializers.Serializers import CompanyCreationSerializer, ProfileSerializer, UserDetailSerializer, \
    AppliedProfileSerializer
from DocumentExtraction.Serializers import ResumeSerializer


class JobTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobTemplate
        exclude = ['id']


class JobSerializer(serializers.ModelSerializer):
    company_name = serializers.SlugRelatedField(slug_field="uid", queryset=Company.objects.all(), required=False)

    class Meta:
        model = JobListing
        exclude = ['id']


class JobListingSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobListing
        exclude = ['id']


class JobDetailSerializer(serializers.ModelSerializer):
    company_name = CompanyCreationSerializer()
    resume_recieved = serializers.SerializerMethodField()

    class Meta:
        model = JobListing
        exclude = ['id']

    def get_resume_recieved(self, obj):
        return obj.job_applied.all().count()

    def create(self, validated_data):
        user = self.context['request'].user
        validated_data['user'] = user
        return super(JobDetailSerializer, self).create(validated_data)


class JobAppliedSerializer(serializers.ModelSerializer):
    job = serializers.SlugRelatedField(slug_field="uid", queryset=JobListing.objects.all())
    resume = serializers.SlugRelatedField(slug_field="profileId", queryset=UserInformation.objects.all())

    class Meta:
        model = JobApplied
        exclude = ['id']
        extra_kwargs = {
            'job': {'required': True},
            'resume': {'required': True},
        }


class JobAppliedDetailSerializer(serializers.ModelSerializer):
    job_applied = JobDetailSerializer()
    job = serializers.SlugRelatedField(slug_field="uid", queryset=JobListing.objects.all(), write_only=True)

    class Meta:
        model = JobApplied
        exclude = ['id', 'applied_by', 'resume']


class JobIAppliedDetailSerializer(serializers.ModelSerializer):
    job = JobDetailSerializer()

    class Meta:
        model = JobApplied
        exclude = ['id', 'applied_by', 'resume']


class JobAppliedBySerializer(serializers.ModelSerializer):
    job = JobDetailSerializer()
    resume = ResumeSerializer()
    applied_by = ProfileSerializer()

    class Meta:
        model = JobApplied
        exclude = ['id']


class JobAppliedsSerializer(serializers.ModelSerializer):
    resume = ResumeSerializer()
    applied_by = ProfileSerializer()

    class Meta:
        model = JobApplied
        exclude = ['id', ]


class JobAppliedListingSerializer(serializers.ModelSerializer):
    job_applied = JobAppliedsSerializer(many=True)
    company_name = CompanyCreationSerializer()
    job = JobTemplateSerializer()

    class Meta:
        model = JobListing
        exclude = ['id']


class SMSTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SMSTemplate
        exclude = ['id']


class ProjectSerializer(serializers.ModelSerializer):
    created_by = serializers.SlugRelatedField(slug_field="id", queryset=User.objects.all())

    class Meta:
        model = Project
        exclude = ['id']


class ProjectPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        exclude = ['id']


class SaveProjectByUserSerializer(serializers.ModelSerializer):
    # project = serializers.UUIDField(write_only=True)
    project = serializers.SlugRelatedField(slug_field="uid", queryset=Project.objects.all())
    saved_by = serializers.SlugRelatedField(slug_field="uid", queryset=User.objects.all())

    class Meta:
        model = SaveProjectByUser
        exclude = ['id']


class ProjectAppliedSerializer(serializers.ModelSerializer):
    project = serializers.SlugRelatedField(slug_field="uid", queryset=Project.objects.all())
    applied_by = serializers.SlugRelatedField(slug_field="uid", queryset=User.objects.all())
    resume = serializers.SlugRelatedField(slug_field="profileId", queryset=UserInformation.objects.all())

    class Meta:
        model = ProjectApplied
        exclude = ['id']


class ApplyJobAsGuestSerializer(serializers.Serializer):
    job = serializers.UUIDField()
    first_name = serializers.CharField(max_length=200)
    last_name = serializers.CharField(max_length=200)
    mobile = serializers.CharField(max_length=200)
    email = serializers.CharField(max_length=200)
    city = serializers.CharField(max_length=200)
    state = serializers.CharField(max_length=200)
    resume = serializers.FileField()

class JobAppliedDetail(serializers.ModelSerializer):
    resume = serializers.SlugRelatedField(slug_field="profileId", queryset=UserInformation.objects.all())
    job = serializers.SlugRelatedField(slug_field="uid", queryset=JobListing.objects.all())
    applied_by = AppliedProfileSerializer()

    class Meta:
        model = JobApplied
        exclude = ['id']
