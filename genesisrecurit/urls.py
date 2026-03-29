from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenRefreshView
)
from Authentication.controller.authentication_views import *
from Authentication.controller.subscription_view import SubscriptionView
from Communication.views import *
from Invoice.views import *
from Job.views import *
from Payment.views import CreateCheckoutSessionView, PurchaseTokenSessionView
from Wallet.views import *
from masterdata.views import *
from .views import *

admin.site.site_header = 'xTalentru'

routers = DefaultRouter()
routers.register("block_keyword", blockKeywordView, basename='Block Keyword View')
routers.register("skill_set", SkillSetView, basename='Skill Set View')
routers.register("city_name", CityNameDetailView, basename='City Name View')
routers.register("city_view", CityView, basename='City View')
routers.register("city_name_view", CityNameView, basename='City Name unique View')
routers.register('blockDomainView', blockDomainView, basename='Block Domain View')
routers.register("country_and_state_view", CountryAndStateView, basename='Country And State View')
routers.register("work_authorization_view", WorkAuthorizationView, basename='Work Authorization View')
routers.register("experience_view", ExperienceModelView, basename='Experience Model View')
routers.register("preposition_view", PrepositionView, basename='Preposition View')
routers.register('job_template', JobTemplateView, basename="Job Template")
routers.register("job", ManageJob, basename="Job API View")
routers.register("get-job", GetJob, basename="Job API")
routers.register("create-job", JobCreationAPIView, basename="Job Creation API View")
routers.register("manage-company", ManageCompanyAPI, basename="Manage Company API")
routers.register("update-company", UpdateCompanyAPI, basename="Update Company API")
routers.register("public-job", PublicManageJob, basename="Public Job View")
routers.register("get-user", ManageUserAPI, basename="User API View")
routers.register("my-user", PresentUserDetail, basename="Present User Detail")
routers.register("manage-user-role", ManageUserRoleAPI, basename="Manage user role API")
routers.register("manage-user-get-role", ManageUserRoleGetAPI, basename="Manage Company Get API")
routers.register('create-user', CreateUser, basename="Create User")
routers.register('upload_resume', ExtensionResumeUploads, basename='public Resume Upload')
routers.register('resume-uploaded', ResumeUpload, basename='Resume Upload')
routers.register("today_resume", LastUpdatedResume, basename="Last Updated Resume")
routers.register('metro', MetroView, basename='MetroView')
routers.register('email_sent', SendEmail, basename="Send Email")
routers.register('company', CompanyView, basename='Company View')
routers.register('skill_type', SkillTypeView, basename='Skill Type View')
routers.register('skill_match', SkillMatchView, basename='Skill Match View')
routers.register('industry', IndustryView, basename='Industry View')
routers.register('industry_sector', IndustrySectorView, basename='Industry Sector View')
routers.register('education', EducationView, basename='Education View')
routers.register('job_title', JobTitleView, basename='Job Title View')
routers.register('work_sector', WorkSectorView, basename='Work Sector')
routers.register('invoice', InvoiceView, basename='Invoice')
routers.register('invoice_list', InvoiceListView, basename='InvoiceListView')
routers.register('smpt_server', SMTPServerView, basename='SMTP Server View')
routers.register('sms_server', SMSServer, basename='SMS Server')
routers.register('send_sms', SendSMS, basename='Send SMS')
routers.register('sms_view', SMSView, basename='SMS View')
routers.register('apply_job', ApplyJobView, basename='Job Applied View')
routers.register('job_i_applied', JobIApplied, basename='Job I Applied')
routers.register('job_application', JobApplicationRecieved, basename='Job Application Recieved')
routers.register('job_applied_listing', ViewJobAppliedListing, basename='ViewJobAppliedListing')
routers.register('company_display_name', CompanyDisplayNameView, basename='Company Display')
routers.register('project', ProjectView, basename='Project')
routers.register('project_view', PublicProjectView, basename='Project View')
routers.register('save_project', SaveProjectByUserView, basename='Save Project By User')
routers.register('applied_for_project', ProjectAppliedView, basename='Project Applied View')
routers.register('detail_get_resume', DetailGetResume, basename="Detail Get Resume")
routers.register("search_job", SearchJobResume, basename="Search Job Resume")
routers.register("upload_single_resume", UploadSingleUserResume, basename="Upload Single user Resume")
routers.register("keyword_exclusion", KeywordExclusionView, basename="Keyword Exclusion")

# Profile Info
routers.register('user_experiece', UserExperienceView, basename='User Experience')
routers.register('user_education', UserEducationView, basename='User education')
routers.register('user_skill', UserSkillView, basename='User Skill')
routers.register('course_and_certification', CourseAndCertificationView, basename='Course Certification')
routers.register('languages', LanguagesView, basename='Language')
routers.register('other_personal', OtherPersonalDetailView, basename='other personal')
routers.register("resume_rating", RateResumeView, basename='resume_rating')

routers.register("coins", CoinsPerMillionView, basename='CoinsPerMillion')
routers.register("email_list", EmailListView, basename="EmailListView")
routers.register("most_earned_profile", MostCoinedProfile, basename="MostCoinedProfile")
routers.register("least_earned_profile", LeastCoinedProfile, basename="LeastCoinedProfile")
routers.register("subscription", SubscriptionView, basename="SubscriptionView")
routers.register("tat_plans", TatMarketView, basename="TatMarketView")

urlpatterns = [
    path('api/admin/', admin.site.urls),
    path('api/', include(routers.urls)),
    path('api/get_otp', ObtainOtpForUser.as_view(), name="Obtain OTP For User"),
    path('api/login', Login.as_view()),
    path("api/logout/", Logout.as_view()),
    path('api/login/temp', LoginWithoutOTP.as_view()),
    path('api/refreshToken', CustomTokenRefreshView.as_view()),
    path('api/verify_token/', VerifyToken.as_view()),
    path("api/phone_verified/", VerifyMobile.as_view(), name="phone_verify"),
    path("api/email_verified/", VerifyEmail.as_view(), name="email_verify"),
    path("api/resend_otp/<uidb64>/<token>", SendOTPView.as_view(), name="Send Otp View"),
    path("api/resendOTPOnmessage", resendOtpOnMessage.as_view(), name="resendOTPOnmessage"),
    path("api/resendOTPOncall", resendOtpOnCall.as_view(), name="resendOTPOncall"),
    path("api/resendOTPOnEmail", resendOtpOnEmail.as_view(), name="resendOTPOnEmail"),
    path("api/changemobileno", ChangeMobileNo.as_view(), name="ChangeMobileNo"),
    path("api/changeemail", ChangeEmail.as_view(), name="ChangeEmail"),
    path("api/resetpassword", ResetPassword.as_view(), name="Reset Password"),
    path("api/new-password/<uidb64>/<token>", NewPasswordSetup.as_view(), name="Activate"),
    path('api/auth/', include('Authentication.urls')),
    path('api/recruite/', include('DocumentExtraction.urls')),
    path('api/jobs/', include('Job.urls')),
    path("api/job_search_filter",JobSearchFiters.as_view(), name="JobSearchFiters"),
    path('api/search_resume', SearchResume.as_view(), name='SearchResume'),
    path('api/public_resume', MarketPlaceResume.as_view(), name='MarketPlaceResume'),
    path('api/list_resume',PublicResume.as_view(), name="PublicResume"),
    path('api/summernote/', include('django_summernote.urls')),
    path('api/job_card/', JobCard.as_view()),
    path("api/all_skill", AllSkillSet.as_view()),
    path('api/account_statistics', AccountStatistics.as_view(), name='Account Statistics'),
    path('api/oauth/', include('social_django.urls', namespace='social')),
    path('api/skill_type_type/', SkillSetTypeView.as_view(), name="Skillset Type"),
    path('api/get_location_attitude', GetLocationAltitude.as_view(), name='Location Altitude'),
    path('api/coin', XtalentruCoin.as_view(), name="Xtalentru Coing"),
    path('api/single_user_dashboard', SingleUserDashboard.as_view(), name='Single User Dashboard'),
    path('api/job_status/<uid>', JobAppliedStatus.as_view(), name='Job Applied Status'),
    path('api/search_application/', SearchJobApplicationRecieved.as_view(), name="Search Job Application"),
    path('api/user_detail/', UserDetailView.as_view(), name='User Detail View'),
    path('all_invoice', GetAllInvoice.as_view(), name="Get All Invoice"),
    path('api/get_permission_list/', UserPermission.as_view(), name="User Permission"),
    path('api/set_permission/', SetPermissionView.as_view(), name="Set Permission View"),
    path('api/set_permission/<uid>', SetPermissionView.as_view(), name="Set Permission View"),
    path("api/changepassword", ChangePassword.as_view(), name="ChangePassword"),
    path("api/profile", MyProfile.as_view(), name="MyProfile"),
    path('api/detail_public_resume', DetailMarketPlaceResume.as_view(), name="Detail Market Place Resume"),
    path('api/detail_search_resume', DetailSearchResume.as_view(), name="Deatil Search Resume"),
    path("api/get_job_count", GetJobCount.as_view(), name="GetJobCount"),
    path("api/allow_job_preferd", AllowJobPrefer.as_view(), name="AllowJobPrefer"),
    path("api/job_dashboard", JobDashboardView.as_view(), name="JobDashboardView"),
    path("api/apply_as_guest", ApplyJobAsGuestView.as_view(), name="Apply Job As Guest View"),
    path("api/applied_job",JobIAppliedList.as_view(), name="Job I Applied List"),
    path("api/dashboard", DashboardApi.as_view(), name="Dashboard Api"),
    path('api/update-user/<uuid:lookup_value>/', UpdateUser.as_view()),
    path('api/profile-user', UpdateProfileDescription.as_view()),
    path('api/least_rated_profile', LeastRatedProfile.as_view()),
    path('api/most_rated_profile', MostRatedProfile.as_view()),
    path("api/invoice_graph", InvoiceGraph.as_view()),
    path("api/convert_tat", ConvertTTTtoTAT.as_view()),
    path("api/convert_ttt", ConvertTATtoTTT.as_view()),
    path("api/my_wallet", WalletView.as_view()),
    path("api/payment", CreateCheckoutSessionView.as_view()),
    path("api/payment/<session>", CreateCheckoutSessionView.as_view()),
    path("api/purchase_coins", PurchaseTokenSessionView.as_view()),
    path("api/purchase_coins/<session>", PurchaseTokenSessionView.as_view()),
    path("api/get_resume/<email>", GetOriginalResume.as_view(), name="Get Original Resume"),
    path("api/qr_gen", QRGenerator.as_view(), name="Qr code generator for 2fa authentication"),
    path("api/verifyotp", VerifyOTP.as_view(), name="2fa otp verify"),
    path("api/verify2fa", Verify2FAStatus.as_view(), name="2fa status"),
    path("api/disable2fa", Disable2FA.as_view(), name="disable 2fa status"),
]

urlpatterns += static("static", document_root=settings.STATIC_ROOT)
urlpatterns += static("static", document_root=settings.MEDIA_ROOT)
