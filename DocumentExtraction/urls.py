from django.urls import path
from .views import *

urlpatterns = [
    path('mark_as_public', MarkResumePublic.as_view(), name="mark_as_public"),
    path('unpublic_resume', MarkedUnpublicResumeView.as_view(), name="Unpublic resume"),
    path('profile_document/<uid>', GetProfileDocumentView.as_view(), name="Get Profile Document View"),
    path('profile_full_document/<uid>', GetProfileFullDocumentView.as_view(), name="Get Profile Full Document View"),
    path('top_selling_resume/<most>', TopSellingResume.as_view(), name="Top Selling Resume"),
    path("resume/delete/<uuid:profile_id>/", ResumeDeleteView.as_view(), name="soft-delete-resume"),
    path("resumes/", ResumeDeleteView.as_view(), name="resume-list")
]
