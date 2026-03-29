from typing import Dict, Any
import pyotp
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from rest_framework_simplejwt.tokens import UntypedToken
from Authentication.models import *
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, api_settings, PasswordField, \
    TokenVerifySerializer
from django.contrib.auth.models import update_last_login
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from ..utils import generate_token
from rest_framework.response import Response
from Communication.Serializers import *
from rest_framework import exceptions
from ..helper import *
from django.conf import settings
from rest_framework.exceptions import ValidationError
from masterdata.models import skill
from datetime import timedelta
from .SubscriptionSerializer import ActiveSubscriptionSerializer


def user_message(user: User):
    message = {
        'full_name': user.full_name(),
        'uid': urlsafe_base64_encode(force_bytes(user.pk)),
        'token': generate_token.make_token(user),
        'site_name': 'LockTrust',
        'site_url': settings.MAIN_URL
    }
    return message


class ProfileSerializer(serializers.ModelSerializer):
    able_to_sent_email = serializers.BooleanField(source="user_details.able_to_sent_email")
    able_to_sent_sms = serializers.BooleanField(source="user_details.able_to_sent_sms")
    current_plan = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['profile', 'full_name', 'email', 'mobile', 'uid', 'userType', 'sub_user', "is_email_verified",
                  "equal_employee_opportunity", "hire_visa_candidates_statement", "about_company_statement",
                  "user_details", 'able_to_sent_email', 'able_to_sent_sms', 'current_plan']

    def get_current_plan(self, obj):
        plan = ActiveSubscription.get_user_plan(obj)
        return [plan.is_active, plan.subscription.name]


class AppliedProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['full_name', 'email', 'mobile', 'uid']


class UserRoleSerializer(serializers.ModelSerializer):
    reporting_to = serializers.SlugRelatedField(slug_field='uid', required=False, queryset=User.objects.all())
    manager_name = serializers.SlugRelatedField(slug_field="first_name", source="manager", read_only=True)
    manager = serializers.SlugRelatedField(slug_field='uid', required=False, queryset=User.objects.all())

    class Meta:
        model = UserRole
        exclude = ['id']
        extra_kwargs = {
            'reporting_to': {'required': False}
        }


class UpdateUserEeoAndVisaAndAboutComp(serializers.ModelSerializer):
    email = serializers.EmailField(allow_null=True, allow_blank=True)
    mobile = serializers.CharField(allow_null=True, allow_blank=True)

    class Meta:
        model = User
        fields = ["equal_employee_opportunity", "hire_visa_candidates_statement", "about_company_statement",
                  "company_name", "email", "mobile", "address"]


class UserRoleGetSerializer(serializers.ModelSerializer):
    reporting_to = serializers.SlugRelatedField(slug_field="full_name", queryset=User.objects.all())
    manager = serializers.SlugRelatedField(slug_field=" full_name", queryset=User.objects.all())
    created_by = serializers.SlugRelatedField(slug_field="full_name", read_only=True)

    class Meta:
        model = UserRole
        exclude = ['id']


class TokenObtainPairSerializerWithoutOTP(TokenObtainPairSerializer):

    def validate(self, attrs: Dict[str, Any]) -> Dict[str, str]:
        instance = super().validate(attrs)
        instance['user_data'] = ProfileSerializer(self.user).data
        return instance


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    code_token = serializers.CharField(max_length=255)
    code = serializers.CharField()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields[self.username_field] = serializers.CharField(required=False)
        self.fields["password"] = PasswordField(required=False)

    def validate(self, attrs):
        uidb64, token = attrs.get('code_token').split("/")

        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)
        except Exception:
            raise ValidationError({"user": "Invalid user"})

        otp_input = int(attrs.get("code"))

        if user.is_2fa and user.is_2fa_activated:

            if not user.otp_secret_key:
                raise ValidationError({"otp": "2FA secret key not configured"})

            totp = pyotp.TOTP(user.otp_secret_key)

            if not totp.verify(str(otp_input), valid_window=1):
                raise ValidationError({"otp": "Invalid authenticator OTP"})


        else:
            if user.phone_otp != otp_input:
                raise ValidationError({"otp": "Invalid phone OTP"})

            if user.expiry_phone_otp <= timezone.now():
                raise ValidationError({"otp": "Phone OTP has expired"})

            user.is_phone_verified = True
            user.is_active = True
            user.save()

        if not generate_token.check_token(user, token):
            raise ValidationError({"token": "Token has expired"})
        refresh = self.get_token(user)
        access_token = refresh.access_token
        access_token.set_exp(from_time=timezone.now(), lifetime=timedelta(minutes=5))

        data = {
            "refresh": str(refresh),
            "access": str(access_token),
            "userData": ProfileSerializer(user).data,
            "user": user
        }

        if api_settings.UPDATE_LAST_LOGIN:
            update_last_login(None, user)

        return data


class CustomTokenVerifySerializer(TokenVerifySerializer):

    def validate(self, attrs: Dict[str, None]) -> Dict[Any, Any]:
        token = UntypedToken(attrs["token"])

        if (
                api_settings.BLACKLIST_AFTER_ROTATION
                and "rest_framework_simplejwt.token_blacklist" in settings.INSTALLED_APPS
        ):
            jti = token.get(api_settings.JTI_CLAIM)
            if BlacklistedToken.objects.filter(token__jti=jti).exists():
                raise ValidationError("Token is blacklisted")

        user_id = token["user_id"]

        user = User.objects.get(id=user_id)
        profile = ProfileSerializer(instance=user).data

        return profile


class UserRegistrationSerializer(serializers.ModelSerializer):
    password2 = serializers.CharField(max_length=255)

    class Meta:
        model = User
        fields = ['id', 'first_name', 'last_name', 'email', 'mobile', 'password', 'password2', 'user_type',
                  'sub_user_type', 'serving_for']

    def create(self, validated_data):
        if validated_data['password'] != validated_data['password2']:
            raise exceptions.ValidationError({"password2": "Password and Confirmed password are not equal"})
        elif validated_data['password'] == "" or validated_data['password2'] == "":
            raise exceptions.ValidationError({"password2": "Password and Confirmed password can not empty"})
        mobile_number = validated_data['mobile'].replace("-", "")
        country_code = ("+91", "+1")
        if mobile_number.startswith(country_code):
            otp = "123456"
        else:
            otp = random.randint(100000, 999999)
        user = User.objects.create_user(
            email=validated_data['email'],
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            mobile=mobile_number,  #validated_data['mobile'].replace("-", ""),
            user_type=validated_data['user_type'],
            sub_user_type=validated_data['sub_user_type'],
            serving_for=validated_data['serving_for'],
            phone_otp=otp,
            expiry_phone_otp=setExpiryDateTimeForOTP(),
        )
        user.set_password(validated_data['password'])
        user.save()
        if mobile_number.startswith(country_code):
            pass
        else:
            send_otp_twilio(otp, user.mobile)

        return Response({"message": "One time password has sent on Mobile", "otp": otp}, status=HTTP_201_CREATED)


class UserManagementSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=False)
    user_role = serializers.SlugRelatedField(slug_field="uid", queryset=UserRole.objects.all())

    class Meta:
        model = User
        fields = ['uid', 'profile', 'first_name', 'last_name', 'email', 'mobile', 'user_role', 'is_active', 'user_type',
                  'created_by']


class PublicProfileSerializer(serializers.ModelSerializer):
    user_rating = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['display_name', 'user_rating', 'rating']

    def get_user_rating(self, obj):
        value = obj.user_user_rating.all().values_list('rating', flat=True)
        try:
            return sum(value) / len(value)
        except ZeroDivisionError:
            pass
        return 0


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["uid", "first_name", "last_name", "email", "mobile", "created_by"]
        # exclude = ['id', 'password']


class UserDetailsSerializer(serializers.ModelSerializer):
    user = serializers.SlugRelatedField(slug_field="uid", queryset=User.objects.all())
    email_api = serializers.SlugRelatedField(slug_field="uid", queryset=SMTPServer.objects.all(), required=False)
    sms_api = serializers.SlugRelatedField(slug_field="uid", queryset=SMSServer.objects.all(), required=False)
    coin_allotted = serializers.IntegerField(default=0, write_only=True)

    class Meta:
        model = UserDetails
        fields = '__all__'

    def create(self, validated_data):
        validated_data.pop("coin_allotted")
        return super().create(validated_data)


class GetUserDetailsSerializer(serializers.ModelSerializer):
    user = UserSerializer()
    email_api = serializers.SlugRelatedField(slug_field="uid", queryset=SMTPServer.objects.all(), required=False)
    sms_api = serializers.SlugRelatedField(slug_field="uid", queryset=SMSServer.objects.all(), required=False)
    coin_allotted = serializers.SerializerMethodField()

    class Meta:
        model = UserDetails
        fields = '__all__'

    def get_coin_allotted(self, obj):
        return obj.user.wallet.first().current_balance


class CompanyCreationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        exclude = ['created_by', 'updated_by']

    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super(CompanyCreationSerializer, self).create(validated_data)

    def update(self, instance, validated_data):
        validated_data['updated_by'] = self.context['request'].user
        return super().update(instance, validated_data)


class UserExperienceSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserExperience
        exclude = ['id']


class UserEducationSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserEducation
        exclude = ['id']


class UserSkillSerializer(serializers.ModelSerializer):
    user = serializers.SlugRelatedField(slug_field="id", queryset=User.objects.all())
    skill = serializers.SlugRelatedField(slug_field="id", queryset=skill.objects.all(), many=True)

    class Meta:
        model = UserSkill
        fields = ['skill', 'user']

    def create(self, validated_data):
        return super().create(validated_data)


class UserReadSkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserSkill
        fields = ['all_set']


class CourseAndCertificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = CourseAndCertification
        exclude = ['id']


class LanguagesSerializer(serializers.ModelSerializer):
    class Meta:
        model = Languages
        exclude = ['id']


class OtherPersonalDetailSerializer(serializers.ModelSerializer):
    user = serializers.SlugRelatedField(slug_field="id", queryset=User.objects.all())

    class Meta:
        model = OtherPersonalDetail
        exclude = ['id', 'position']


class UserDetailSerializer(serializers.ModelSerializer):
    user_experience = UserExperienceSerializer(many=True)
    user_education = UserEducationSerializer(many=True)
    user_skill = UserReadSkillSerializer()
    user_certification = CourseAndCertificationSerializer(many=True)
    user_languages = LanguagesSerializer(many=True)
    user_personal_detail = OtherPersonalDetailSerializer()

    class Meta:
        model = User
        fields = ['full_name', 'user_experience', 'user_education', 'user_skill', 'user_certification',
                  'user_languages', 'user_personal_detail']


class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PermissionPattern
        fields = '__all__'


class ProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['uid', 'mobile', 'user_type', 'sub_user_type']
