from django_summernote.admin import SummernoteModelAdmin
from django.contrib import admin
from .models import *


# Register your models here.

@admin.register(JobListing)
class JobListingAdmin(SummernoteModelAdmin):
    list_display = ['job_listing_id', 'company_name', 'job_type', 'hiring_for', 'created_by']
    readonly_fields = ['posted']
    summernote_fields = ['description']
    list_display_links = ['job_listing_id']


@admin.register(JobApplied)
class JobAppliedAdmin(admin.ModelAdmin):
    list_display = ['applied_by', 'job']


@admin.register(JobTemplate)
class JobTemplateAdmin(admin.ModelAdmin):
    list_display = ['job_title', 'keyword']


@admin.register(SMSTemplate)
class SMSTemplateAdmin(admin.ModelAdmin):
    list_display = ['sms_body', 'created_by']


@admin.register(Project)
class ProjectAdmin(SummernoteModelAdmin):
    list_display = ['project_title']
    summernote_fields = ['project_description']


@admin.register(ProjectManagement)
class ProjectManagementAdmin(admin.ModelAdmin):
    list_display = ['user', 'title', 'hourly_rate', 'get_skill', 'role', 'project_url', 'completion_date']
