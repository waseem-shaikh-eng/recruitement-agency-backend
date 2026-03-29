from django.contrib import admin
from .models import *
from django import forms
from django_summernote.admin import SummernoteModelAdmin

@admin.register(UserInformation)
class UserInformationAdmin(SummernoteModelAdmin):
    list_display = ['full_name', 'mobile', 'email', 'address', 'city', 'state', 'Zipcode',
                    'version', 'updated', "resume_rating", 'upload_by', 'marked_public']
    readonly_fields = ['profileId', 'version', 'upload_by', 'owned_by', 'upload_by_user', 'updated']
    search_fields = ['first_name', 'last_name', 'email', 'secondary_email']
    ordering = ['-updated']
    list_display_links = ['full_name', 'mobile', 'email']


    def render_change_form(self, request, context, *args, **kwargs):
        form_instance = context['adminform'].form
        for key, field in form_instance.fields.items():
            if isinstance(field.widget, (forms.TextInput, forms.EmailInput)):
                field.widget.attrs.update({'placeholder': field.label})
        return super().render_change_form(request, context, *args, **kwargs)


@admin.register(ResumeRating)
class ResumeRatingAdmin(admin.ModelAdmin):
    list_display = ['user', 'resume', 'rating']


@admin.register(ContactMethod)
class ContactMethodeAdmin(admin.ModelAdmin):
    list_display = ['resume', 'last_email_sent', 'last_sms_sent', 'contact_type', 'send_by']


@admin.register(TotalCalculation)
class TotalCalculationAdmin(admin.ModelAdmin):
    list_display = ['current_unique_resume', 'platform_charges']

    def has_add_permission(self, request):return False
    # def has_change_permission(self, request, obj=None): return False
    # def has_delete_permission(self, request, obj=None):return False
