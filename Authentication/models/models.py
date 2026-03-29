import random
import re

from django.db import models
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
import uuid
from django.conf import settings
from twilio.rest import Client
from faker import Faker
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
import string


authProcess = ((1, "SignUp"),
               (2, "Login"))

duration = ((1, 'Daily'),
            (2, 'Weekly'),
            (3, 'Bi-weekly'),
            (4, 'Monthly'))

METHOD = [
    ('create', 'Create'),
    ('update', 'Update'),
    ('view', 'View'),
    ('delete', 'Delete')
]


def setExpiryDateTimeForOTP():
    return timezone.now() + timezone.timedelta(minutes=10)


def setSuperUser():
    user = User.objects.filter(is_superuser=True).first()
    return user


class UserRole(models.Model):
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    name = models.CharField(max_length=250)
    reporting_to = models.ForeignKey('User', on_delete=models.SET_NULL, related_name="reporting_to", null=True)
    manager = models.ForeignKey('User', on_delete=models.SET_NULL, related_name="manager", null=True, blank=True)
    created_by = models.ForeignKey('User', on_delete=models.SET_NULL, related_name="user_role_created_by", null=True)

    def __str__(self):
        return self.name


Tier = ((1, 'I'),
        (2, 'II'),
        (3, 'III'))


class CustomUserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):

        if email is None:
            raise TypeError('Users must have an email address.')

        user = self.model(email=self.normalize_email(email), **extra_fields)
        user.set_password(password)
        user.save()
        return user

    def create_superuser(self, email, password, **kwargs):

        if password is None:
            raise TypeError('Superusers must have a password.')

        user = self.create_user(email, password, **kwargs)
        user.is_superuser = True
        user.is_active = True
        user.is_staff = True
        user.save()
        return user

    @staticmethod
    def send_otp(otp, mobile):
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        message = client.messages.create(body=f'Your one time password is {otp}',
                                         from_=settings.TWILIO_PHONE_NO,
                                         to=mobile)
        print(message.sid)


userType = [(1, 'Individual'),
            (2, 'Enterprise')]

sub_user = [
    (1, "Job Seeker"),
    (2, 'Freelancer'),
    (3, "Recruiter"),
    (4, "Recruitment Agency"),
    (5, 'Enterprise'),
    (6, "Freelance Enterprise")
]


class User(AbstractBaseUser, PermissionsMixin):
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    profile = models.FileField(
        verbose_name="Profile",
        upload_to="profile",
        blank=True,
        null=True
    )
    first_name = models.CharField(max_length=20, blank=True,
                                  null=True)
    last_name = models.CharField(max_length=20, blank=True,
                                 null=True)

    display_name = models.CharField(max_length=255, blank=True)

    company_name = models.CharField(max_length=255, blank=True)

    address = models.TextField(blank=True)

    email = models.EmailField(
        verbose_name="Email",
        unique=True
    )
    mobile = models.CharField(
        verbose_name="Mobile",
        max_length=20,
        # unique=True,
    )
    city = models.CharField(
        verbose_name="City",
        max_length=25,
        blank=True,
        null=True
    )
    user_type = models.IntegerField(
        verbose_name="User Type",
        blank=True,
        null=True,
        choices=userType,
        default=1
    )
    sub_user_type = models.IntegerField(
        verbose_name="User Type",
        blank=True,
        null=True,
        choices=sub_user,
        default=1)
    created_by = models.ForeignKey("User", on_delete=models.SET(setSuperUser), blank=True, null=True,
                                   related_name="created_by_user")
    serving_for = models.CharField(max_length=3, default="USA")
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    date_joined = models.DateTimeField(_('date joined'), default=timezone.now)
    last_login = models.DateTimeField(_('last login'), blank=True, null=True)
    is_phone_verified = models.BooleanField(default=False)
    is_email_verified = models.BooleanField(default=False)
    phone_otp = models.IntegerField(blank=True, null=True)
    expiry_phone_otp = models.DateTimeField(default=timezone.now)
    email_otp = models.IntegerField(blank=True, null=True)
    expiry_email_otp = models.DateTimeField(default=timezone.now)
    equal_employee_opportunity = models.TextField(blank=True)
    hire_visa_candidates_statement = models.TextField(blank=True, db_column="hire_visa_candidates_Statement")
    about_company_statement = models.TextField(blank=True)
    rating = models.FloatField(default=0.0)
    company_code = models.CharField(max_length=3, blank=True)
    otp_secret_key = models.CharField(max_length=64, null=True, blank=True)
    is_2fa = models.BooleanField(default=False)
    is_2fa_activated = models.BooleanField(default=False)
    objects = CustomUserManager()
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name', 'mobile', 'user_type', 'sub_user_type']
    EMAIL_FIELD = 'email'

    class Meta:
        swappable = 'AUTH_USER_MODEL'
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def clean(self):
        super().clean()
        self.email = self.__class__.objects.normalize_email(self.email)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def userType(self):
        for i in userType:
            if self.user_type == i[0]:
                return i[1].lower()
        return f"{self.user_type}"

    def sub_user(self):
        for i in sub_user:
            if self.sub_user_type == i[0]:
                return i[1].lower()
        return f"{self.user_type}"


@receiver(pre_save, sender=User)
def saveUser(sender, instance, **kwargs):
    instance.display_name = Faker().name()
    if not instance.company_code:
        klass = instance.__class__
        is_flag = True
        while is_flag:
            characters = ''.join(random.choices(string.ascii_letters, k=3)).upper()
            if not klass.objects.filter(company_code=characters).exists():
                is_flag=False
                instance.company_code = characters
        print(f"company code setup done for {instance.first_name}")


@receiver(post_save, sender=User)
def createWallet(sender, instance, **kwargs):
    from Wallet.create_wallet import create_walllet
    from masterdata.models import BlockKeyword, EmailList
    email = instance.email
    phone = instance.mobile
    company_name = instance.company_name
    address = instance.address
    user = setSuperUser()
    if email:
        domain = re.search("(?<=@)[^.]+(?=\.)", email)
        #if len(domain) >= 1:
        if domain and len(domain.group()) > 0:
            val = EmailList.objects.filter(domain=domain[0])
            if not val:
                _, created = BlockKeyword.objects.get_or_create(keyword=email, created_by=user)
        else:
            return
    if phone:
        _, created = BlockKeyword.objects.get_or_create(keyword=re.sub(r'[^a-zA-Z0-9\s]', '', phone), created_by=user)
    if company_name:
        _, created = BlockKeyword.objects.get_or_create(keyword=company_name, created_by=user)
    if address:
        _, created = BlockKeyword.objects.get_or_create(keyword=address, created_by=user)
    create_walllet(instance)


class BaseModel(models.Model):
    uid = models.UUIDField(default=uuid.uuid4, editable=False)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True, related_name="%(class)s_created_by",)
    created_at = models.DateTimeField(default=timezone.now)
    updated_by = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True, related_name="%(class)s_updated_by")
    updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        abstract = True


class UserDetails(models.Model):
    uid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='user_details')
    street_address = models.CharField(max_length=50, blank=True)
    zip = models.CharField(max_length=10, blank=True)
    city = models.CharField(max_length=50, blank=True)
    state = models.CharField(max_length=50, blank=True)
    website = models.URLField(blank=True)
    view_limit = models.IntegerField(default=0)
    email_per_day = models.IntegerField(default=100)
    able_to_sent_email = models.BooleanField(default=False)
    email_api = models.ForeignKey("Communication.SMTPServer", on_delete=models.SET_NULL, null=True, related_name='%(class)s_email_api')
    able_to_sent_sms = models.BooleanField(default=False)
    sms_api = models.ForeignKey("Communication.SMSServer", on_delete=models.SET_NULL, null=True, related_name='%(class)s_sms_api')
    sms_per_day = models.IntegerField(default=100)
    can_purchase_resume = models.IntegerField(default=0)
    purchase_resume_duration = models.IntegerField(choices=duration, default=1)

    def __str__(self):
        return self.user.first_name

    def save(self, *args, **kwargs):
        if not self.uid:
            self.uid = uuid.uuid4()
        return super().save(*args, **kwargs)


class OneTimePassword(BaseModel):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="%(class)s_one_time_password")
    one_time_password_for_mobile = models.IntegerField(blank=True, null=True)
    one_time_password_for_email = models.IntegerField(blank=True, null=True)
    process = models.IntegerField(default=1, choices=authProcess)
    expiryDate = models.DateTimeField(default=setExpiryDateTimeForOTP)


class Company(BaseModel):
    full_name = models.CharField(max_length=100)

    display_name = models.CharField(max_length=100)

    created_by = models.ForeignKey("User", on_delete=models.SET(setSuperUser), blank=True, null=True,
                                   related_name="created_by_company")

    class Meta:
        verbose_name = 'Company'
        verbose_name_plural = 'Companies'

    def __str__(self):
        return self.full_name


class UserProfileRating(BaseModel):
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='user_user_rating')
    rate_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='profile_rate_by')
    rating = models.FloatField(default=0.0, null=True)
    rated_at = models.DateTimeField(default=timezone.now, editable=False)

    def __str__(self):
        return f"{self.user} is rated by {self.rate_by} {self.rating} star"


class UserExperience(BaseModel):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='user_experience')
    company_name = models.CharField(max_length=100)
    job_role = models.CharField(max_length=200)
    working_from = models.DateField()
    currently_working = models.BooleanField(default=False)
    working_to = models.DateField()
    description = models.TextField(blank=True)

    def __str__(self):
        return f"{self.user.full_name()} working in {self.company_name}"


class UserEducation(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='user_education')
    institute_name = models.CharField(max_length=100)
    degree = models.CharField(max_length=200)
    specialization = models.CharField(max_length=200)
    working_from = models.DateField()
    working_to = models.DateField(blank=True)
    description = models.TextField(blank=True)
    course_type = models.CharField(max_length=200)

    def __str__(self):
        return self.user.full_name()


class UserSkill(BaseModel):
    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, related_name='user_skill')
    skill = models.ManyToManyField('masterdata.Skill')

    # def __str__(self):
    #     return self.user.full_name()

    def all_set(self):
        return ",".join([x.name for x in self.skill.all()])


COURSE_TYPE = enumerate(['Online self paced', 'Online instructure Led', 'Blended (Online+Classroom)', 'Classroom'],
                        start=1)


class CourseAndCertification(BaseModel):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='user_certification')
    course = models.CharField(max_length=255)
    institute = models.CharField(max_length=200)
    duration_from = models.DateField()
    duration_to = models.DateField(blank=True, null=True)
    course_type = models.IntegerField(choices=COURSE_TYPE)
    valid_till = models.DateField(blank=True, null=True)
    does_not_expire = models.BooleanField(default=False)

    def __str__(self):
        return self.user.full_name()


LEVEL = enumerate(['Beginner', 'Proficient', 'Expert'], start=1)


class Languages(BaseModel):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='user_languages')
    language = models.CharField(max_length=50)
    level = models.IntegerField(choices=LEVEL)
    is_read = models.BooleanField(default=False)
    is_write = models.BooleanField(default=False)
    is_speak = models.BooleanField(default=False)

    def __str__(self):
        return self.user.full_name()


GENDER = enumerate(['Male', 'Female', 'Other'], start=1)
NOTICE_PERIOD = enumerate(['Serving Notice Period', 'Immediate joiner', '1 Month', '2 Month', '3 Month'], start=1)


class OtherPersonalDetail(BaseModel):
    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, related_name='user_personal_detail')
    gender = models.IntegerField(choices=GENDER)
    birth_date = models.DateField(blank=True)
    title = models.CharField(max_length=255)
    position = models.ForeignKey(to='masterdata.Position', on_delete=models.SET_NULL, null=True, blank=True)
    can_work_hour_per_week = models.IntegerField(default=30)
    contract_to_hire = models.BooleanField(default=False)
    current_ctc = models.FloatField(default=0)
    confidential = models.BooleanField(default=False)
    expected_ctc = models.FloatField(default=0)
    negotiation = models.BooleanField(default=False)
    notice_period = models.IntegerField(choices=NOTICE_PERIOD, default=3)
    linkedin_url = models.URLField(blank=True)
    git_url = models.URLField(blank=True)
    twitter_url = models.URLField(blank=True)
    facebook_url = models.URLField(blank=True)
    tumblr_url = models.URLField(blank=True)

    def __str__(self):
        return self.user.full_name()


class PermissionPattern(models.Model):
    module = models.CharField(max_length=30, verbose_name='Module')
    method = models.CharField(max_length=30, verbose_name='Component', choices=METHOD)

    def __str__(self):
        return f"{self.method}_{self.module.strip().lower()}"

    @property
    def codename(self):
        return f"{self.method}_{self.module.strip().lower()}"


class UserSession(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    token = models.TextField()
    current_jti = models.CharField(max_length=255, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.full_name}"

class BlacklistedToken(models.Model):
    jti = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
