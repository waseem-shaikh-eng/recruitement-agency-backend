import base64
import tempfile

from PIL import Image
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
from django.db.models import Count
from django.http import JsonResponse
from django_filters.rest_framework import DjangoFilterBackend
from pdf2image import convert_from_bytes
from rest_framework import status
from rest_framework.filters import SearchFilter
import pdfkit
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.status import *
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from rest_framework.pagination import LimitOffsetPagination
from DocumentExtraction.helpers import extractDocument, resume_rating, convertDocxToPdf, decodeString
from genesisrecurit.JwtAuthentication import JwtCustomAuthentication
from .Serializers import *
from django.conf import settings
from rest_framework.exceptions import NotFound, PermissionDenied
from django.utils import timezone
from datetime import timedelta
from rest_framework.generics import ListAPIView


class JobTemplateView(ModelViewSet):
    queryset = JobTemplate.objects.all()
    serializer_class = JobTemplateSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    lookup_field = 'uid'
    pagination_class = LimitOffsetPagination
    max_limit = 10

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        return super(JobTemplateView, self).create(request, *args, **kwargs)

    def get_queryset(self):
        return self.queryset.filter(created_by=self.request.user)


class ManageJob(ModelViewSet):
    queryset = JobListing.objects.all()
    serializer_class = JobListingSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticatedOrReadOnly]
    filterset_fields = {
        'location': ["in", "exact"],
        'job_name': ["in", "exact"],
        'company_name__display_name': ["in", "exact"],
        'job_type': ["in", "exact"]
    }
    search_fields = ['job_name', 'company_name__display_name', 'keyword']
    lookup_field = "uid"
    pagination_class = LimitOffsetPagination
    max_limit = 10

    def get_queryset(self):
        return self.queryset.objects.filter(company_name__created_by__id=self.request.user.id)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        return super(ManageJob, self).create(request, *args, **kwargs)


class SMSView(ModelViewSet):
    queryset = SMSTemplate.objects.all()
    serializer_class = SMSTemplateSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_field = "uid"
    pagination_class = LimitOffsetPagination
    max_limit = 10

    def get_queryset(self):
        return self.queryset.filter(created_by=self.request.user)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        return super(SMSView, self).create(request, *args, **kwargs)


class GetJob(ModelViewSet):
    queryset = JobListing.objects.all()
    serializer_class = JobDetailSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_field = "uid"
    http_method_names = ['get']
    pagination_class = LimitOffsetPagination
    max_limit = 10
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_fields = ['is_active', 'is_preferred']
    search_fields = ['job_name', "job_description", "keyword"]

    def get_queryset(self):
        return self.queryset.filter(created_by=self.request.user)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        return super(GetJob, self).create(request, *args, **kwargs)



class GetJobApplicationFullDocumentView(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, uid, profileId):
        is_html = False
        try:
            try:
                job = request.user.joblisting_created_by.get(uid=uid)
            except JobListing.DoesNotExist:
                raise ValidationError({"message": "Job not found"})
            applied_job = job.job_applied.get(resume__profileId = profileId)
            ui = applied_job.resume
            context = {}
            counter = 1
            file = ui.file
            pdf_temp = tempfile.NamedTemporaryFile(suffix='.pdf', delete=False)
            if ".docx" in file.name:
                convertDocxToPdf(pdf_temp, file)
                images = convert_from_bytes(pdf_temp.read())
                pdf_temp.close()
            elif ".html" in file.name or ".htm" in file.name:
                is_html = True
                fstr = file.read()
                html_content = decodeString(fstr)
                html_content = re.sub(r'<IMG[^>]*>', '', html_content)
                pdfkit.from_string(html_content, pdf_temp.name)
                images = convert_from_bytes(pdf_temp.read())
            else:
                images = convert_from_bytes(file.read())
            if images:
                for first_page_image in images:
                    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp_image:
                        first_page_image.save(tmp_image.name, format="JPEG")
                    if counter == 1:
                        if is_html:
                            image = Image.open(tmp_image.name)
                            image = image.crop((0, 700, image.width, image.height))
                            image.save(tmp_image.name, format="JPEG")
                        else:
                            image = Image.open(tmp_image.name)
                            image.save(tmp_image.name, format="JPEG")
                    if counter == len(images)-1 and is_html:
                        continue

                    with open(tmp_image.name, "rb") as img_file:
                        image_bytes = img_file.read()
                        image_base64 = base64.b64encode(image_bytes).decode('utf-8')
                        context[f"page_{counter}"] = image_base64
                        counter += 1
                        os.unlink(tmp_image.name)
            return JsonResponse(context)
        except JobApplied.DoesNotExist:
            raise ValidationError({"message": "No job application recieved"})
        except TypeError as e:
            raise e


class JobAppliedStatus(APIView):
    queryset = JobApplied.objects.all()
    serializer_class = JobDetailSerializer
    authentication_classes = [JwtCustomAuthentication]
    pagination_class = LimitOffsetPagination
    max_limit = 10

    @transaction.atomic
    def post(self, requests, uid):
        data = requests.data
        job_applied = self.queryset.get(uid=uid)
        job_applied.status = data['status']
        job_applied.save()
        return Response({'message': 'complete'}, status=HTTP_200_OK)


class PublicManageJob(ModelViewSet):
    queryset = JobListing.objects.all()
    serializer_class = JobDetailSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_url_kwarg = "slug"
    filter_backends = [DjangoFilterBackend, SearchFilter]
    search_fields = ['position']
    filterset_fields = ['min_experience']

    def get_queryset(self):
        if not self.request.user.is_authenticated:
            return self.queryset
        else:
            return self.queryset.exclude(
                id__in=self.request.user.applied_by.all().values_list('job_id', flat=True)).order_by('-posted')

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        return super(PublicManageJob, self).create(request, *args, **kwargs)


class JobIApplied(ModelViewSet):
    queryset = JobApplied.objects.all()
    serializer_class = JobAppliedDetailSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['job']

    def get_queryset(self):
        if self.request.user.user_type == 1:
            return self.queryset.filter(applied_by=self.request.user).order_by('-applied_on')
        else:
            return self.queryset.filter(job__company_name__created_by=self.request.user).order_by('-applied_on')

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        return super(JobIApplied, self).create(request, *args, **kwargs)


class JobIAppliedList(ListAPIView):
    queryset = JobApplied.objects.all()
    serializer_class = JobIAppliedDetailSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        if self.request.user.sub_user_type == 1:
            return self.queryset.filter(applied_by=self.request.user).order_by('-applied_on')
        else:
            return self.queryset.filter(job__company_name__created_by=self.request.user).order_by('-applied_on')


class JobApplicationRecieved(ModelViewSet):
    queryset = JobApplied.objects.all()
    serializer_class = JobAppliedBySerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        if self.request.user.user_type == 1:
            return self.queryset.filter(applied_by=self.request.user).order_by('-applied_on')
        else:
            return self.queryset.filter(job__company_name__created_by=self.request.user).order_by('-applied_on')

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        return super(JobApplicationRecieved, self).create(request, *args, **kwargs)


class SearchJobApplicationRecieved(APIView):
    queryset = JobApplied.objects.all()
    serializer_class = JobAppliedBySerializer

    @transaction.atomic
    def post(self, request):
        data = request.data
        queryset = self.queryset
        if data.get('name'):
            queryset = self.queryset.filter(
                Q(applied_by__first_name__icontains=data['name']) | Q(applied_by__last_name__icontains=data['name']))
        if data.get('position'):
            queryset = self.queryset.filter(job__job_name__icontains=data['position'])
        ser = self.serializer_class(queryset, many=True)
        return Response(ser.data, status=HTTP_201_CREATED)


class JobSearchFiters(APIView):

    def get(self, request):
        data = request.query_params
        query = data.get("query")
        q = Q(job_name__icontains=query) | Q(company_name__full_name__icontains=query) |Q(keyword__icontains=query)
        queryset = JobListing.objects.filter(q)
        total = queryset.count()
        location = queryset.annotate(count=Count('location')).order_by("count").values("location", "count")
        byTitle = queryset.values('job_name').annotate(count=Count('job_name')).order_by("count")
        byCompany = queryset.values('company_name__display_name').annotate(count=Count('company_name__display_name')).order_by("count")
        byJobType = queryset.values('job_type').annotate(count=Count('job_type')).order_by("count")
        ctx = {
            "byLocation": location,
            "byTitle": byTitle,
            "byCompany": byCompany,
            "byJobType": byJobType,
            "total": total
        }
        return Response(ctx, status=HTTP_200_OK)


class SearchJobResume(ModelViewSet):
    queryset = JobListing.objects.filter(is_active = True).order_by("-created_at")
    serializer_class = JobDetailSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_fields = [ 'location', 'job_name', 'company_name__display_name', 'job_type' ]
    search_fields = ['job_name', 'company_name__display_name', 'keyword']
    lookup_field = "uid"

class GetJobCount(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.joblisting_created_by.count() > settings.JOB_COUNT:
            return Response({"message": f"You have created {settings.JOB_COUNT} jobs. Please delete one first"}, status=HTTP_403_FORBIDDEN)
        return Response({"message":"user"}, status=HTTP_200_OK)


class JobDashboardView(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    queryset = JobListing.objects.all()

    def get(self, request):
        today = timezone.now()
        last_30_days = today - timedelta(days=30)
        last_7_days = today - timedelta(days=7)

        ctx = {
            "new_posted_job": 0,
            "job_expiring": 0,
            "got_response_on": 0,
            "total_submission": 0,
            "active_job": 0,
            "active_job_slot_left": 0,
            "active_preferred_slot": 0,
            "active_preferred_slot_left": 0
        }
        try:
            self.queryset = self.queryset.filter(created_by = request.user)
        except JobListing.DoesNotExist:
            return Response(ctx, status=HTTP_200_OK)
        try:
            new_posted_job =  self.queryset.filter(created_at__gte = last_30_days).count()
        except JobListing.DoesNotExist:
            new_posted_job =  0
        try:
            job_expiring =  self.queryset.filter(last_date_to_apply__lte = last_7_days).count()
        except JobListing.DoesNotExist:
            job_expiring =  0
        try:
            active_job =  self.queryset.filter(is_active=True).count()
        except JobListing.DoesNotExist:
            active_job =  0
        try:
            active_preferred_slot =  self.queryset.filter(is_preferred = True).count()
        except JobListing.DoesNotExist:
            active_preferred_slot =  0

        active_job_slot_left = settings.JOB_COUNT - active_job
        active_preferred_slot_left = settings.PREFERRED_JOB - active_preferred_slot

        total_submission = sum([x.job_applied.count() for x in self.queryset.all()])

        got_response_on = 0

        for q in self.queryset.all():
            if q.job_applied.count() > 0:
                got_response_on += 1

        ctx = {
            "new_posted_job": new_posted_job,
            "job_expiring": job_expiring,
            "got_response_on": got_response_on,
            "total_submission": total_submission,
            "active_job": active_job,
            "active_job_slot_left": active_job_slot_left,
            "active_preferred_slot": active_preferred_slot,
            "active_preferred_slot_left": active_preferred_slot_left
        }

        return Response(ctx, status=HTTP_200_OK)


class AllowJobPrefer(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    queryset = JobListing.objects.all()

    def get(self, request, uid):
        try:
            data = self.queryset.get(uid = uid, created_by=request.user)
            a = self.queryset.filter(created_by=request.user, is_preferred=True).count()
            if not data.is_preferred and a > settings.PREFERRED_JOB:
                raise PermissionDenied({"message": "Preferred Job slot full. Please deactivate one preference"})
            data.is_preferred = True
            data.save()
            return Response({"message": "Now Active"}, status=HTTP_200_OK)
        except JobListing.DoesNotExist:
            raise NotFound({"message":"Job not found"})


class JobCreationAPIView(ModelViewSet):
    queryset = JobListing.objects.all()
    serializer_class = JobSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    lookup_field = 'uid'

    def get_queryset(self):
        return self.queryset.filter(created_by=self.request.user)

    def create(self, request, *args, **kwargs):
        request.data["created_by"] = request.user.pk
        request.data["updated_by"] = request.user.pk
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        request.data["updated_by"] = request.user.pk
        request.data["updated_at"] = timezone.now()
        return super().update(request, *args, **kwargs)
    
    def partial_update(self, request, *args, **kwargs):
        if request.data.get("is_preferred"):
            count = self.queryset.filter(created_by = request.user).exclude(uid = kwargs.get(self.lookup_field)).filter(is_preferred = True).count()
            total = TotalCalculation.objects.all().first()
            if count >= total.preferred_job:
                raise ValidationError({"message": "total limit of preferred slot exceed, kindly disable one to proceed"})
        request.data["updated_by"] = request.user.pk
        request.data["updated_at"] = timezone.now()
        return super().partial_update(request, *args, **kwargs)


class ApplyJobView(ModelViewSet):
    queryset = JobApplied.objects.all()
    serializer_class = JobAppliedSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        request.data['applied_by'] = request.user.pk
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        instance = serializer.instance
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            f"user_{instance.job.created_by.uid}",
            {
                "type": "send_notification",
                "message": f"You have received the new profile for Job ({instance.job.job_req})-{instance.job.job_name}",
                "profileId": instance.resume.id,
                "job_id": str(instance.job.uid),
                "timestamp": timezone.now().timestamp()
            }
        )
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def get_queryset(self):
        return self.queryset.filter(created_by=self.request.user)


class ViewJobAppliedListing(ModelViewSet):
    serializer_class = JobAppliedListingSerializer
    queryset = JobListing.objects.all()
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    lookup_field = 'uid'

    def get_queryset(self):
        return self.queryset.filter(company_name__created_by__id=self.request.user.id)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        return super(ViewJobAppliedListing, self).create(request, *args, **kwargs)


class ProjectView(ModelViewSet):
    queryset = Project.objects.all()
    serializer_class = ProjectSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    lookup_field = 'uid'

    def get_queryset(self):
        return self.queryset.filter(created_by=self.request.user)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        return super(ProjectView, self).create(request, *args, **kwargs)


class PublicProjectView(ModelViewSet):
    queryset = Project.objects.all()
    serializer_class = ProjectPublicSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    lookup_field = 'uid'
    filter_backends = [DjangoFilterBackend, SearchFilter]
    search_fields = ['$project_headline', '$project_title', '$project_description']
    filterset_fields = ['project_headline', 'project_title', 'project_description']

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        return super(PublicProjectView, self).create(request, *args, **kwargs)

    def get_queryset(self):
        return self.queryset.filter(created_by=self.request.user)


class SaveProjectByUserView(ModelViewSet):
    queryset = SaveProjectByUser.objects.all()
    serializer_class = SaveProjectByUserSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    filter_backends = [SearchFilter]
    search_fields = ['project__uid', 'status']
    lookup_field = 'uid'

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        return super(SaveProjectByUserView, self).create(request, *args, **kwargs)

    def get_queryset(self):
        return self.queryset.filter(created_by=self.request.user)

    # @transaction.atomic
    # def create(self, request, *args, **kwargs):
    #     project_uid = request.data['project']
    #     try:
    #         project = Project.objects.get(uid=project_uid)
    #         request.data['project'] = project.pk
    #         request.data['saved_by'] = request.user.pk
    #         return super().create(request, *args, **kwargs)
    #     except Project.DoesNotExist:
    #         raise ValidationError({'saved_by': 'Invalid project uid'})


class ProjectAppliedView(ModelViewSet):
    queryset = ProjectApplied.objects.all()
    serializer_class = ProjectAppliedSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    filter_backends = [SearchFilter]
    search_fields = ['project__uid', 'status']
    lookup_field = 'uid'

    def create(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        return super(ProjectAppliedView, self).create(request, *args, **kwargs)

    def get_queryset(self):
        return self.queryset.filter(created_by=self.request.user)


class ApplyJobAsGuestView(APIView):
    serializer_class = ApplyJobAsGuestSerializer

    @transaction.atomic
    def post(self, request):
        data = request.data
        app = ApplyJobAsGuestSerializer(data=data)
        if app.is_valid():
            """
            check job exist
            create profile
            extract resume
            apply job
            """
            job_data = app.validated_data
            try:
                job = JobListing.objects.get(uid=job_data['job'])
            except JobListing.DoesNotExist:
                return Response({'details': 'Job does not exist'}, status=HTTP_404_NOT_FOUND)

            first_name = app.validated_data.get("first_name")
            last_name = app.validated_data.get("last_name")
            mobile = app.validated_data.get("mobile")
            email = app.validated_data.get("email")
            current_city = app.validated_data.get("city")
            current_state = app.validated_data.get("state")
            try:
                user = User.objects.get(email=email)
            except User.DoesNotExist:
                user = User.objects.create_user(email=email, first_name=first_name, last_name=last_name, mobile=mobile)
                user.set_password("skjnsjkfds knsng fskjns kjnkjsn gjksdnfgjkdfg nfkjd gf")
                user.is_active = False
                user.is_block = False
                user.save()
            resume = request.FILES['resume']
            name, extension = os.path.splitext(resume.name)
            resume_data = UserInformation(upload_by=user, file=resume)
            output = extractDocument(extension, resume, request.data.get('original_data') or "", user)
            resume_data.first_name = output.get('first_name')
            resume_data.last_name = output.get('last_name')
            resume_data.email = output['email'][0] if output.get('email') else ""
            resume_data.secondary_email = output['email'][1] if len(output.get('email')) >= 2 else ""
            resume_data.mobile = output['mobile'][0] if output.get('mobile') else ""
            resume_data.secondary_mobile = output['mobile'][1] if len(output.get('mobile')) >= 2 else ""
            resume_data.Zipcode = output['Zipcode'] if output.get('Zipcode') else ""
            resume_data.state = output['state'] if output.get('state') else ""
            resume_data.city = output['city'] if output.get('city') else ""
            resume_data.address = output['address'] if output.get('address') else ""
            resume_data.experience = output["experience"] if output.get("experience") else ""
            resume_data.original_data = output["original_data"] if output.get("original_data") else ""
            resume_data.state = output['state'] if output.get('state') else ""
            resume_data.city = output['city'] if output.get('city') else ""
            resume_data.address = output['address'] if output.get("address") else ""
            resume_data.linkedInUrl = output['linkedIn'] if output.get('linkedIn') else ""
            resume_data.original_data = output['actual_data'] if output.get('actual_data') else ""
            resume_data.experience = output.get('experience') if output.get('experience') else ""
            resume_data.last_job_city = output.get('last_job_city')
            resume_data.last_job_Zipcode = output.get('last_job_zipcode')
            resume_data.last_job_state = output.get('last_job_state')
            resume_data.with_mobile_zipcode = output.get("with_mobile_zipcode")
            resume_data.with_mobile_city = output.get("with_mobile_city")
            resume_data.with_mobile_state = output.get("with_mobile_state")
            resume_data.template_data = output.get('template_data') if output.get('template_data') else ""
            resume_data.work_status = output['workStatus'] if output['workStatus'] else request.data.get(
                'work_status')
            resume_ratings = resume_rating(request.data)
            resume_data.resume_rating = resume_ratings['score']
            resume_data.reason = resume_ratings['reason']
            resume_data.save()
            JobApplied.objects.create(job=job, applied_by = user, resume = resume_data, current_city=current_city, current_state=current_state)
            #instance = app.instance
            channel_layer = get_channel_layer()
            async_to_sync(channel_layer.group_send)(
                f"user_{str(job.created_by.uid)}",
                {
                    "type": "send_notification",
                    "message": f"You have received the new profile for Job ({job.job_req})-{job.job_name}",
                    "profileId": str(resume_data.profileId),
                    "job_id": str(job.uid),
                    "timestamp": timezone.now().timestamp()
                }
            )
            return Response({"message":"Congratulation!🎊 you have successfully applied for job"})
        return Response(app.errors, status=400)


class GetResumeForJob(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, uid):
        try:
            job = request.user.joblisting_created_by.get(uid=uid)
            return Response(JobAppliedDetail(job.job_applied.all(), many=True).data, status=200)
        except JobListing.DoesNotExist:
            raise ValidationError({"message": "no job found"})


class ChangeApplicationStatus(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, uid, resume, status):
        try:
            job = request.user.joblisting_created_by.get(uid=uid)
            resume = JobApplied.objects.get(job__uid=uid, resume__profileId=resume)
            resume.status = status
            resume.save()
            return Response({"message": status}, status=HTTP_200_OK)
        except JobListing.DoesNotExist:
            raise ValidationError({"message": "no job found"})
        except JobApplied.DoesNotExist:
            raise ValidationError({"message": "application not found"})
        except UserInformation.DoesNotExist:
            raise ValidationError({"message": "Resume not found"})
