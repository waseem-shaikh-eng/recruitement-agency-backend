from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext, gettext_lazy as _
from Authentication.models.models import *
from django_summernote.admin import SummernoteModelAdmin


class UserDetail(admin.StackedInline):
    model = UserDetails


@admin.register(User)
class UserPanel(UserAdmin):
    model = User
    change_user_password_template = None
    fieldsets = (
        (None, {'fields': ('profile', 'email', 'password')}),
        (_('Personal info'), {'fields': (
            'first_name', 'last_name', 'mobile', 'rating', 'otp_secret_key', 'is_2fa', 'is_2fa_activated',
            'created_by')}),
        (_('User Type'), {
            'fields': (
                'user_type', 'sub_user_type'),
        }),
        (_('Activation Status'), {
            'fields': (
                'is_active', 'is_phone_verified', 'is_email_verified'),
        }),
        (_('Permissions'), {
            'fields': ('is_staff', 'is_superuser',
                       'groups', 'user_permissions'),
        }),
        (_('Important dates'), {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2'),
        }),
    )
    list_display = ('email', 'display_name', 'full_name', 'mobile', 'sub_user_type', 'is_staff',)
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'groups')
    search_fields = ('first_name', 'last_name', 'email', 'mobile')
    ordering = ('date_joined',)
    required = ('first_name', 'last_name')
    filter_horizontal = ('groups', 'user_permissions',)
    inlines = [UserDetail]
    readonly_fields = ["display_name"]


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_by']


@admin.register(Company)
class CompanyAdmin(SummernoteModelAdmin):
    list_display = ['full_name', 'display_name']


@admin.register(UserProfileRating)
class UserProfileReview(admin.ModelAdmin):
    list_display = ['user', 'rate_by', 'rating']


@admin.register(UserExperience)
class UserEducationAdmin(admin.ModelAdmin):
    list_display = ['user', 'company_name', 'job_role', 'working_from', 'working_to', 'currently_working']


@admin.register(UserEducation)
class UserEducationAdmin(admin.ModelAdmin):
    list_display = ['user', 'institute_name', 'degree', 'specialization']


@admin.register(UserSkill)
class UserSkillAdmin(admin.ModelAdmin):
    list_display = ['user', 'all_set']


@admin.register(CourseAndCertification)
class CourseAndCertificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'course', 'institute', 'course_type', 'duration_from', 'duration_to']


@admin.register(Languages)
class LanguagesAdmin(admin.ModelAdmin):
    list_display = ['user', 'language', 'level', 'is_read', 'is_write', 'is_speak']


@admin.register(OtherPersonalDetail)
class OtherPersonalDetailAdmin(admin.ModelAdmin):
    list_display = ['user', 'gender', 'birth_date', 'current_ctc', 'expected_ctc', 'negotiation', 'notice_period']


@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    list_display = ["user", "updated_at"]
    readonly_fields = ["user", "updated_at"]

    def has_change_permission(self, request, obj=None):
        return False

    def has_add_permission(self, request):
        return False
