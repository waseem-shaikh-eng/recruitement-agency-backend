from rest_framework import serializers
import ast
from masterdata.models import Zipcode
from .models import *
from Authentication.serializers.Serializers import PublicProfileSerializer


class ResumeRatingSerializer(serializers.ModelSerializer):
    resume = serializers.SlugRelatedField(queryset=UserInformation.objects.all(), slug_field="profileId")

    class Meta:
        model = ResumeRating
        exclude = ['id']


class UploadResumeSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserInformation
        exclude = ['id', 'resume_hash']

    def validate(self, attrs):
        email = attrs.get('email')
        mobile = attrs.get('mobile')

        request = self.context.get("request")

        if email:
            if UserInformation.objects.filter(
                    email=email,
                    upload_by=request.user,
                    is_deleted=False
            ).exists():
                raise serializers.ValidationError({
                    "email": "This email is already taken"
                })

        if mobile:
            if UserInformation.objects.filter(
                    mobile=mobile,
                    upload_by=request.user,
                    is_deleted=False
            ).exists():
                raise serializers.ValidationError({
                    "mobile": "This mobile number is already taken"
                })

        return attrs

    def create(self, validated_data):

        original_data = validated_data.get("original_data")
        email = validated_data.get("email")
        secondary_email = validated_data.get("secondary_email")

        if original_data:
            resume_hash = hashlib.sha256(
                original_data.encode("utf-8")
            ).hexdigest()
        else:
            resume_hash = hashlib.sha256(
                safe_encode(email) + safe_encode(secondary_email)
            ).hexdigest()

        request = self.context.get("request")

        if UserInformation.objects.filter(
                resume_hash=resume_hash,
                upload_by=request.user,
                is_deleted=False
        ).exists():
            raise serializers.ValidationError({
                "resume": "You have already uploaded this resume"
            })

        validated_data["resume_hash"] = resume_hash
        return super().create(validated_data)


class ResumeSerializer(serializers.ModelSerializer):
    resume_rate = serializers.SerializerMethodField(read_only=True)
    resume_sold = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = UserInformation
        exclude = ['email_body', 'desired_status', 'desired_job', 'desired_salary', 'availability', 'change_data',
                   'document_type', 'experience', 'experience_years', 'file', 'marked_public_on', 'original_data',
                   'occupation', 'selectedLocation', 'technicalSkill', 'template_data', 'willingnessToTravel',
                   'search_data']

    def get_resume_rate(self, obj):
        value = obj.resume_ratings.all().values_list('rating', flat=True)
        try:
            return sum(value) / len(value)
        except ZeroDivisionError:
            pass
        return 0

    def get_resume_sold(self, obj):
        value = obj.resumes.count()
        return value


class DetailResumeSerializer(serializers.ModelSerializer):
    resume_rate = serializers.SerializerMethodField()
    resume_sold = serializers.SerializerMethodField()

    class Meta:
        model = UserInformation
        fields = '__all__'

    def get_resume_rate(self, obj):
        value = obj.resume_ratings.all().values_list('rating', flat=True)
        try:
            return sum(value) / len(value)
        except ZeroDivisionError:
            pass
        return 0

    def get_resume_sold(self, obj):
        value = obj.resumes.count()
        return value


class PublicResumeSerializer(serializers.ModelSerializer):
    owned_by = PublicProfileSerializer()
    resume_rate = serializers.SerializerMethodField()
    work_location_point = serializers.SerializerMethodField(allow_null=True)
    living_location = serializers.SerializerMethodField(allow_null=True)
    last_working_location = serializers.SerializerMethodField(allow_null=True)

    class Meta:
        model = UserInformation
        fields = ['profileId', 'Zipcode', 'city', 'state', 'last_job_Zipcode', 'last_job_city', 'last_job_state',
                  'with_mobile_zipcode', 'with_mobile_city', 'with_mobile_state', 'address', 'experience',
                  'technicalSkill', 'work_status', 'relocate', 'currentCareer', 'industry', 'industry_sector',
                  'job_title', 'company', 'education', 'skill_type', 'skillMatch', 'owned_by', 'updated',
                  'resume_rate', 'resume_price', 'search_data', 'work_location', 'work_location_point',
                  'living_location', 'last_working_location']

    def get_resume_rate(self, obj):
        value = obj.resume_ratings.all().values_list('rating', flat=True)
        try:
            return sum(value) / len(value)
        except ZeroDivisionError:
            return 0

    def get_work_location_point(self, obj):
        try:
            result = []
            if obj.work_location:
                location = ast.literal_eval(obj.work_location)
                for loc in location:
                    zip = Zipcode.objects.filter(city__icontains=loc[0], state__icontains=loc[1])
                    if zip:
                        result.append(zip[0].to_dict())
            return result
        except Exception as e:
            pass

    def get_living_location(self, obj):
        q = Q()
        if obj.city:
            q &= Q(city__icontains=obj.city)
        if obj.state:
            q &= Q(state__icontains=obj.state)
        if q:
            zip = Zipcode.objects.filter(q)
            if zip:
                return zip[0].to_dict()
        return None

    def get_last_working_location(self, obj):
        if obj.last_job_city and obj.last_job_state:
            zip = Zipcode.objects.filter(city__icontains=obj.last_job_city, state__icontains=obj.last_job_state)
            if zip:
                return zip[0].to_dict()
        return None


class DetailPublicResumeSerializer(serializers.ModelSerializer):
    owned_by = PublicProfileSerializer()
    resume_rate = serializers.SerializerMethodField()

    class Meta:
        model = UserInformation
        fields = '__all__'

    def get_resume_rate(self, obj):
        value = obj.resume_ratings.all().values_list('rating', flat=True)
        try:
            return sum(value) / len(value)
        except ZeroDivisionError:
            return 0


class PurchaseSerializer(serializers.ModelSerializer):
    purchased_by = serializers.SlugRelatedField(slug_field="uid", queryset=User.objects.all())
    resume = serializers.SlugRelatedField(slug_field="profileId", queryset=UserInformation.objects.all())

    class Meta:
        model = Purchase
        exclude = ['id']


class ResumeList(serializers.ModelSerializer):
    class Meta:
        model = UserInformation
        fields = '__all__'


class ResumeSearchSerializer(serializers.ModelSerializer):
    upload_by = serializers.SlugRelatedField(slug_field="uid", queryset=User.objects.all())
    owned_by = serializers.SlugRelatedField(slug_field="uid", queryset=User.objects.all())
    work_location_point = serializers.SerializerMethodField(allow_null=True)
    living_location = serializers.SerializerMethodField(allow_null=True)
    last_working_location = serializers.SerializerMethodField(allow_null=True)

    class Meta:
        model = UserInformation
        exclude = ['email_body', 'desired_status', 'desired_job', 'desired_salary', 'availability', 'change_data',
                   'document_type', 'experience', 'experience_years', 'file', 'marked_public_on', 'original_data',
                   'occupation', 'selectedLocation', 'technicalSkill', 'willingnessToTravel', 'template_data']

    def get_work_location_point(self, obj):
        result = []
        # if obj.work_location:
        #     location = ast.literal_eval(obj.work_location)
        #     for loc in location:
        #         zip = Zipcode.objects.filter(city__icontains=loc[0], state__icontains=loc[1])
        #         if zip:
        #             result.append(zip[0].to_dict())
        return result

    def get_living_location(self, obj):
        q = Q()
        if obj.city:
            q &= Q(city__icontains=obj.city)
        if obj.state:
            q &= Q(state__icontains=obj.state)
        if q:
            zip = Zipcode.objects.filter(q)
            if zip:
                return zip[0].to_dict()
        return None

    def get_last_working_location(self, obj):
        if obj.last_job_city and obj.last_job_state:
            zip = Zipcode.objects.filter(city__icontains=obj.last_job_city, state__icontains=obj.last_job_state)
            if zip:
                return zip[0].to_dict()
        return None


class DetailResumeSearchSerializer(serializers.ModelSerializer):
    upload_by = serializers.SlugRelatedField(slug_field="uid", queryset=User.objects.all())
    owned_by = serializers.SlugRelatedField(slug_field="uid", queryset=User.objects.all())

    class Meta:
        model = UserInformation
        fields = '__all__'


class ResumeInvoiceSerializer(serializers.ModelSerializer):
    resume_ratings = serializers.SerializerMethodField()

    class Meta:
        model = UserInformation
        exclude = ['id']

    def get_resume_ratings(self, obj):
        ab = obj.resume_ratings.filter(user=self.context['request'].user).values_list('rating', flat=True)
        if ab:
            rating = sum(ab)
            return rating
        return 0
