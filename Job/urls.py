from django.contrib import admin
from django.urls import path
from .views import *

urlpatterns = [
    path("get_resume_for_job/<uid>", GetResumeForJob.as_view(), name="GetResumeForJob"),
    path("chang_status/<uid>/<resume>/<status>", ChangeApplicationStatus.as_view(), name="ChangeApplicationStatus"),
    path("get_candidate_details/<uid>/<profileId>", GetJobApplicationFullDocumentView.as_view(), name="GetJobApplicationFullDocumentView")
]
