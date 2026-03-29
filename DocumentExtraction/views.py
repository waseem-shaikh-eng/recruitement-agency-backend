import base64
import email
import json
import tempfile
from django.shortcuts import get_object_or_404
from PIL import Image
from django.db import transaction
from django.db.models.functions import Random
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter
from pdf2image import convert_from_bytes
import pdfkit
from rest_framework.exceptions import *
from rest_framework.generics import ListAPIView
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.status import *
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from rest_framework_simplejwt.authentication import JWTAuthentication

from .models import *
from Authentication.models import *
from Wallet.models import Wallet
from genesisrecurit.JwtAuthentication import JwtCustomAuthentication, JwtDesktopAuthentication
from .DataExtraction import *
from .Serializers import *
from .helpers import convertDocxToPdf, decodeString, get_current_selling_value, get_resume_value
from django.core.cache import cache


class GetOriginalResume(APIView):
    queryset = UserInformation.objects.all().order_by("-updated")
    serializer_class = UploadResumeSerializer
    authentication_classes = [JwtDesktopAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, email):
        original_data = cache.get(f"{request.user.uid}#{email}")
        if not original_data:
            result = get_object_or_404(UserInformation, Q(email=email) | Q(secondary_email=email))
            original_data = result.original_data
            cache.set(f"{request.user.uid}#{email}", original_data)
            cache.set(f"{request.user.uid}#{result.secondary_email}", original_data)
        return Response({"content": original_data})


class ExtensionResumeUploads(ModelViewSet):
    queryset = UserInformation.objects.all().order_by("-updated")
    serializer_class = UploadResumeSerializer
    authentication_classes = [JwtDesktopAuthentication]
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_fields = ['email', 'marked_public', 'work_status']
    search_fields = ['first_name', 'last_name', 'original_data']
    lookup_field = 'profileId'

    def get_queryset(self):
        return self.queryset.filter(upload_by=self.request.user, is_deleted = False)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        if request.user.sub_user_type in [1, 2]:
            if request.user.owned_by.count() >= 10:
                raise ValidationError({'now allow': 'your maximum limit exceed'})
        file = request.FILES['file']
        if not file:
            raise ValidationError({"file": "file is missing"})
        else:
            name, extension = os.path.splitext(file.name)
            if extension.lower() not in ['.docx', '.doc', '.pdf', '.html', '.htm', '.eml', ]:
                raise ValidationError({"file": "Invalid file formate"})
        data = request.data.get("json")
        data = json.loads(data)
        original_data = data.get("original_data", "")
        email = data.get("email", "")
        secondary_email = data.get("secondary_email", "")
        request.data.update(data)
        request.data['upload_by_user'] = request.user.uid
        request.data['upload_by'] = request.user.pk
        request.data['updated'] = timezone.now()
        if request.user.user_type == 4:
            request.data['owned_by'] = request.user.created_by.pk
        else:
            request.data['owned_by'] = request.user.pk
        instance = super(ExtensionResumeUploads, self).create(request, *args, **kwargs)
        cache.set(f"{request.user.uid}#{email}", original_data)
        if secondary_email:
            cache.set(f"{request.user.uid}#{secondary_email}", original_data)
        return instance


class UploadSingleUserResume(ModelViewSet):
    queryset = UserInformation.objects.all()
    serializer_class = UploadResumeSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    lookup_field = 'profileId'

    def get_queryset(self):
        return self.queryset.filter(upload_by=self.request.user)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        if request.user.sub_user_type in [1, 2]:
            if request.user.owned_by.count() >= 10:
                raise ValidationError({'now allow': 'your maximum limit exceed'})
        email = []
        file = request.FILES['file']
        request.data['upload_by_user'] = request.user.uid
        request.data['upload_by'] = request.user.pk
        request.data['updated'] = timezone.now()
        if not request.data.get('email'):
            raise ValidationError({"message": "EMail Id information not found"})
        if request.user.user_type == 4:
            request.data['owned_by'] = request.user.created_by.pk
        else:
            request.data['owned_by'] = request.user.pk
        if file:
            name, extension = os.path.splitext(file.name)
            output = self.extractDocument(extension, file, request.user, "")
            if not isinstance(output, dict):
                return NotImplemented("Error in data extraction")
            if isinstance(output, dict) and 'html' in output.keys() and output["html"] == "html file":
                output_data = extractData(request.data.get("original_data"))
                email.append(request.data['email'])
                if request.data.get('secondary_mobile'):
                    email.append(request.data.get('secondary_mobile'))
                return super(UploadSingleUserResume, self).create(request, *args, **kwargs)
            if output['version']['duplicate'] == 1:
                return Response({"message": "Already Exist"}, status=HTTP_406_NOT_ACCEPTABLE)
            request.data['first_name'] = output.get('first_name')
            request.data['last_name'] = output.get('last_name')
            request.data['email'] = output['email'][0] if output.get('email') else ""
            request.data['secondary_email'] = output['email'][1] if len(output.get('email')) >= 2 else ""
            request.data['mobile'] = output['mobile'][0] if output.get('mobile') else ""
            request.data['secondary_mobile'] = output['mobile'][1] if len(output.get('mobile')) >= 2 else ""
            request.data['Zipcode'] = output['Zipcode'] if output.get('Zipcode') else ""
            request.data["experience"] = output["experience"] if output.get("experience") else ""
            request.data["original_data"] = output["original_data"] if output.get("original_data") else ""
            request.data['state'] = output['state'] if output.get('state') else ""
            request.data['city'] = output['city'] if output.get('city') else ""
            request.data['address'] = output['address'] if output.get("address") else ""
            request.data['linkedInUrl'] = output['linkedIn'] if output.get('linkedIn') else ""
            request.data['original_data'] = output['actual_data'] if output.get('actual_data') else ""
            request.data['experience'] = output.get('experience') if output.get('experience') else ""
            request.data['last_job_city'] = output.get('last_job_city')
            request.data['last_job_Zipcode'] = output.get('last_job_zipcode')
            request.data['last_job_state'] = output.get('last_job_state')
            request.data['with_mobile_zipcode'] = output.get("with_mobile_zipcode")
            request.data['with_mobile_city'] = output.get("with_mobile_city")
            request.data['with_mobile_state'] = output.get("with_mobile_state")
            request.data['template_data'] = output.get('template_data') if output.get('template_data') else ""
            request.data['version'] = output['version']['ver']
            request.data['change_data'] = output['version']['change_data']
            request.data['work_status'] = output['workStatus'] if output['workStatus'] else request.data.get(
                'work_status')
            request.data['work_location'] = output['work_location'] if output['work_location'] else request.data.get(
                'work_location')
            resume_rating = self.resume_rating(request.data)
            request.data['resume_rating'] = resume_rating['score']
            request.data['reason'] = resume_rating['reason']
            if request.data['version'] == 1:
                tc = TotalCalculation.objects.all().first()
                tc.current_unique_resume += 1
                tc.save()
            cache.set(f"{request.user.uid}#{email}", request.data["original_data"])
            if request.data['secondary_email']:
                cache.set(f"{request.user.uid}#{request.data['secondary_email']}", request.data["original_data"])
            return super(UploadSingleUserResume, self).create(request, *args, **kwargs)
        else:
            return Response({"message": "file is missing"}, status=HTTP_400_BAD_REQUEST)

    @staticmethod
    def extractDocument(extension, file=None, user=None, body=""):
        docExtensionList = ['.docs', '.docx']
        if extension.lower() in docExtensionList:
            return readDocumentFile(filename=file, body=body, user=user)
        elif extension.lower() == ".pdf":
            return readPdf(filename=file, user=user)
        elif extension.lower() in '.eml':
            msg = email.message_from_file(open(file))
            attachments = msg.get_payload()
            for attachment in attachments:
                filename = attachment.get_filename()
                if filename:
                    name, extension = os.path.splitext(attachment.get_filename())
                    with open(f"{settings.MEDIA_ROOT}/{filename}", 'wb+') as fp:
                        fp.write(attachment.get_payload(decode=True))
                    return extension.extractDocument(extension, f"{settings.MEDIA_ROOT}/{filename}",
                                                     emailBody=attachments)
                else:
                    continue
        else:
            return {"html": "html file"}

    @staticmethod
    def resume_rating(object):
        total = 9
        obtain = 9
        reason = ""
        if not object.get("email"):
            obtain = 1
            reason = "email and phone missing"
            percent = (obtain / total) * 100
            return {"score": obtain, "reason": reason}
        if not object.get('mobile'):
            obtain -= 1
            reason += "mobile missing"
        if not object.get('first_name') and not object.get('last_name'):
            obtain -= 1
            reason += "name not found"
        if not object.get('address'):
            obtain -= 1
            reason += "address missing, "
        if not object.get('skill'):
            obtain -= 1
            reason += "skill missing, "
        if not object.get('experience'):
            obtain -= 1
            reason += "experience missing"
        if not object.get('work_status'):
            obtain -= 1
            reason += "work_status missing"
        if not object.get('relocate'):
            obtain -= 1
            reason += "relocate missing"
        percent = (obtain / total) * 100
        return {"score": percent, "reason": reason}


class ResumeUpload(ModelViewSet):
    queryset = UserInformation.objects.all()
    serializer_class = UploadResumeSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    lookup_field = 'profileId'

    def get_queryset(self):
        return self.queryset.filter(upload_by=self.request.user)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        if request.user.sub_user_type in [1, 2]:
            if request.user.owned_by.count() >= 10:
                raise ValidationError({'now allow': 'your maximum limit exceed'})
        email = []
        data = request.data.get("json")
        if data:
            data = json.loads(data)
            request.data.update(data)
        file = request.FILES['file']
        request.data['upload_by_user'] = request.user.uid
        request.data['upload_by'] = request.user.pk
        request.data['updated'] = timezone.now()
        if not request.data['email']:
            raise ValidationError({"message": "EMail Id information not found"})
        if request.user.user_type == 4:
            request.data['owned_by'] = request.user.created_by.pk
        else:
            request.data['owned_by'] = request.user.pk
        if file:
            name, extension = os.path.splitext(file.name)
            output = self.extractDocument(extension, file, request.data.get('original_data'), request.user)
            if not isinstance(output, dict):
                return NotImplemented("Error in data extraction")
            if isinstance(output, dict) and 'html' in output.keys() and output["html"] == "html file":
                email.append(request.data['email'])
                if request.data.get('secondary_mobile'):
                    email.append(request.data.get('secondary_mobile'))
                version = setVersion(request.data.get('original_data'), email, request.user)
                if version['duplicate'] == 1:
                    raise ValidationError({"message": "Already Exist"})
                instance = super(ResumeUpload, self).create(request, *args, **kwargs)
                return instance
            version = setVersion(output['actual_data'], [request.data.get('email')], request.user)
            if version['duplicate'] == 1:
                raise ValidationError({"message": "Already Exist"})
            request.data['version'] = version['ver']
            request.data['change_data'] = version['change_data']
            if version['duplicate'] == 1:
                return Response({"message": "Already Exist"}, status=HTTP_406_NOT_ACCEPTABLE)
            request.data['first_name'] = output['first_name'] if (
                    output['first_name'] and len(output['first_name']) < 10) else request.data.get('first_name')
            request.data['last_name'] = output['last_name'] if (
                    output['last_name'] and len(output['last_name']) < 10) else request.data.get('last_name')
            request.data['email'] = output['email'][0] if output['email'] else request.data.get('email')
            request.data['secondary_email'] = output['email'][1] if len(output['email']) >= 2 else request.data.get(
                'secondary_email')
            request.data['mobile'] = output['mobile'][0] if output['mobile'] else request.data.get('mobile')
            request.data['secondary_mobile'] = output['mobile'][1] if len(output['mobile']) >= 2 else request.data.get(
                'secondary_mobile')
            request.data['Zipcode'] = output['Zipcode'] if (
                    output['Zipcode'] and len(output['Zipcode']) < 6) else request.data.get('Zipcode')
            request.data['state'] = output['state'] if (
                    output['state'] and len(output['state']) <= 15) else request.data.get('state')
            request.data['city'] = output['city'] if (
                    output['city'] and len(output['city']) <= 15) else request.data.get('city')
            request.data['address'] = output['address']
            request.data['linkedInUrl'] = output['linkedIn'] if request.data.get('linkedInUrl') == 'not found' else \
                request.data.get('linkedInUrl')
            request.data['original_data'] = output['actual_data'] if output['actual_data'] else request.data.get(
                'original_data')
            request.data['experience'] = output['experience']
            request.data['last_job_city'] = output.get('last_job_city')
            request.data['last_job_Zipcode'] = output.get('last_job_zipcode')
            request.data['last_job_state'] = output.get('last_job_state')
            request.data['with_mobile_zipcode'] = output.get("with_mobile_zipcode")
            request.data['with_mobile_city'] = output.get("with_mobile_city")
            request.data['with_mobile_state'] = output.get("with_mobile_state")
            request.data['template_data'] = output.get('template_data') + request.data.get(
                'template_data') if output.get('template_data') else request.data.get('template_data')
            request.data['work_status'] = output['workStatus'] if output['workStatus'] else request.data.get(
                'work_status')
            request.data['work_location'] = output['work_location'] if output['work_location'] else request.data.get(
                'work_location')
            resume_rating = self.resume_rating(request.data)
            request.data['resume_rating'] = resume_rating['score']
            request.data['reason'] = resume_rating['reason']
            if request.data['version'] == 1:
                tc = TotalCalculation.objects.all().first()
                tc.current_unique_resume += 1
                tc.save()
            cache.set(f"{request.user.uid}#{request.data['email']}", request.data["original_data"])
            if request.data['secondary_email']:
                cache.set(f"{request.user.uid}#{request.data['secondary_email']}", request.data["original_data"])
            return super(ResumeUpload, self).create(request, *args, **kwargs)
        else:
            return Response({"message": "file is missing"}, status=HTTP_400_BAD_REQUEST)

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        old_data = UserInformation.objects.get(profileId=self.kwargs['profileId'])
        request.data['file'] = old_data.file
        resume_rating = self.resume_rating(request.data)
        request.data['resume_rating'] = resume_rating['score']
        request.data['reason'] = resume_rating['reason']
        return super(ResumeUpload, self).update(request, *args, **kwargs)

    @staticmethod
    def extractDocument(extension, file=None, body="", user=None):
        docExtensionList = ['.docs', '.docx']
        if extension.lower() in docExtensionList:
            return readDocumentFile(filename=file, body=body, user=user)
        elif extension.lower() == ".pdf":
            return readPdf(filename=file, user=user)
        elif extension.lower() in '.eml':
            msg = email.message_from_file(open(file))
            attachments = msg.get_payload()
            for attachment in attachments:
                filename = attachment.get_filename()
                if filename:
                    name, extension = os.path.splitext(attachment.get_filename())
                    with open(f"{settings.MEDIA_ROOT}/{filename}", 'wb+') as fp:
                        fp.write(attachment.get_payload(decode=True))
                    return extension.extractDocument(extension, f"{settings.MEDIA_ROOT}/{filename}",
                                                     emailBody=attachments)
                else:
                    continue
        else:
            return {"html": "html file"}

    @staticmethod
    def resume_rating(object):
        total = 9
        obtain = 9
        reason = ""
        if not object.get("email"):
            obtain = 1
            reason = "email and phone missing"
            percent = (obtain / total) * 100
            return {"score": obtain, "reason": reason}
        if not object.get('mobile'):
            obtain -= 1
            reason += "mobile missing"
        if not object.get('first_name') and not object.get('last_name'):
            obtain -= 1
            reason += "name not found"
        if not object.get('address'):
            obtain -= 1
            reason += "address missing, "
        if not object.get('skill'):
            obtain -= 1
            reason += "skill missing, "
        if not object.get('experience'):
            obtain -= 1
            reason += "experience missing"
        if not object.get('work_status'):
            obtain -= 1
            reason += "work_status missing"
        if not object.get('relocate'):
            obtain -= 1
            reason += "relocate missing"
        percent = (obtain / total) * 100
        return {"score": percent, "reason": reason}


class GetResume(ModelViewSet):
    queryset = UserInformation.objects.all()
    serializer_class = UploadResumeSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['marked_public', 'work_status']
    lookup_field = 'profileId'

    def get_queryset(self):
        return self.queryset.filter(upload_by=self.request.user)


class LastUpdatedResume(ModelViewSet):
    queryset = UserInformation.objects.all()
    serializer_class = ResumeSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['marked_public', 'work_status']
    lookup_field = 'profileId'

    def get_queryset(self):
        today = timezone.now()
        return self.queryset.filter(
            Q(updated__day=today.day, updated__month=today.month, updated__year=today.year) or Q(
                updated__month=today.month, updated__year=today.year), upload_by=self.request.user).order_by("updated")


class DetailGetResume(ModelViewSet):
    queryset = UserInformation.objects.all()
    serializer_class = DetailResumeSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['marked_public', 'work_status']
    lookup_field = 'profileId'

    def get_queryset(self):
        return self.queryset.filter(upload_by=self.request.user)


class SearchResume(ListAPIView):
    queryset = UserInformation.objects.all().order_by(Random())
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = ResumeSearchSerializer

    def get_queryset(self):
        query = self.queryset.search(user=self.request.user, **self.request.data)
        return query

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)


class DetailSearchResume(ListAPIView):
    queryset = UserInformation.objects.all()
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = DetailResumeSearchSerializer

    def get_queryset(self):
        return self.queryset.search(user=self.request.user, **self.request.data)

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)


class MarkResumePublic(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        coin = get_current_selling_value()
        wallet_coin = get_resume_value()
        user = request.user
        if user.created_by:
            user = user.created_by
        array_of_resume = request.data
        if not array_of_resume:
            raise ValidationError({"message": "No uid found"})
        resumes = UserInformation.objects.filter(profileId__in=array_of_resume, upload_by=request.user,
                                                 marked_public=False)
        for resume in resumes:
            if not resume.email:
                resume.delete()
                continue
            resume.marked_public = True
            resume.resume_price = coin
            resume.marked_public_on = timezone.now()
            resume.save()
        wa = Wallet.objects.get(user=user)
        wa.current_balance += wallet_coin
        wa.save()
        user.save()
        return Response({"message": "marked as public"}, status=HTTP_200_OK)


class MarkedUnpublicResumeView(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        coin = get_current_selling_value()
        wallet_coin = get_resume_value()
        user = request.user
        user_wallet = Wallet.objects.get(user=user)
        array_of_resume = request.data
        resumes = UserInformation.objects.filter(profileId__in=array_of_resume, upload_by=request.user,
                                                 marked_public=True)
        for resume in resumes:
            if not resume.email:
                resume.delete()
                continue
            resume.marked_public = False
            resume.marked_public_on = timezone.now()
            resume.save()
            user_wallet.current_balance -= wallet_coin
            user_wallet.save()
        user.save()
        return Response({"message": "marked as non public"}, status=HTTP_200_OK)


class PurchaseView(ModelViewSet):
    queryset = Purchase.objects.all()
    serializer_class = PurchaseSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    lookup_field = 'uid'

    def get_queryset(self):
        return self.queryset.filter(purchased_by=self.request.user, expired_at__lte=timezone.now())

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        try:
            resume = UserInformation.objects.get(profileId=request.data['uid'])
        except UserInformation.DoesNotExist:
            raise ValidationError({"resume": "Invalid resume Id"})
        request.data['purchased_by'] = request.user
        instance = super(PurchaseView, self).create(request, *args, **kwargs)
        request.user.talentru_coin -= resume.resume_price
        resume.owned_by += resume.resume_price
        resume.save()
        request.user.save()
        return instance


class MarketPlaceResume(ListAPIView):
    queryset = UserInformation.objects.filter(marked_public=True).order_by(Random())
    serializer_class = PublicResumeSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        self.request.data['exclude'] = True
        self.request.data['user'] = self.request.user
        purchased_id = self.queryset.filter(resumes__purchased_by=self.request.user).values_list('id', flat=True)
        self.queryset = self.queryset.exclude(id__in=purchased_id)
        return self.queryset.search(**self.request.data)

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)


class DetailMarketPlaceResume(ListAPIView):
    queryset = UserInformation.objects.all()
    serializer_class = DetailPublicResumeSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        self.request.data['exclude'] = True
        user = self.request.user
        if not user.is_anonymous:
            self.request.data["user"] = user
        else:
            self.request.data["public"] = True
        purchased_id = self.queryset.filter(resumes__purchased_by=self.request.user).values_list('id', flat=True)
        self.queryset = self.queryset.exclude(id__in=purchased_id)
        return self.queryset.search(**self.request.data)

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)


class PublicResume(ListAPIView):
    queryset = UserInformation.objects.filter(marked_public=True).order_by(Random())
    serializer_class = PublicResumeSerializer
    authentication_classes = [JwtCustomAuthentication]

    def get_queryset(self):
        self.request.data['exclude'] = True
        user = self.request.user
        if not user.is_anonymous:
            self.request.data["user"] = user
            purchased_id = self.queryset.filter(resumes__purchased_by=self.request.user).values_list('id', flat=True)
            self.queryset = self.queryset.exclude(id__in=purchased_id)
        else:
            self.request.data["public"] = True
        if user.is_anonymous:
            return self.queryset
        return self.queryset.search(**self.request.data)

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)


class GetProfileDocumentView(APIView):
    queryset = UserInformation.objects.all()

    def get(self, request, uid):
        is_html = False
        try:
            ui = self.queryset.get(profileId=uid)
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
                string = file.read()
                html_content = decodeString(string)
                pdfkit.from_string(html_content, pdf_temp.name)
                images = convert_from_bytes(pdf_temp.read())
            else:
                images = convert_from_bytes(file.read())
            if images:
                for first_page_image in images:
                    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp_image:
                        first_page_image.save(tmp_image.name, format="JPEG")
                    if counter == 1:
                        image = Image.open(tmp_image.name)
                        if is_html:
                            image = image.crop((0, 800, image.width, image.height))
                        else:
                            image = image.crop((0, 450, image.width, image.height))
                        image.save(tmp_image.name, format="JPEG")
                    if counter == len(images) - 1 and is_html:
                        continue

                    with open(tmp_image.name, "rb") as img_file:
                        image_bytes = img_file.read()
                        image_base64 = base64.b64encode(image_bytes).decode('utf-8')
                        context[f"page_{counter}"] = image_base64
                        counter += 1
                        os.unlink(tmp_image.name)
                    break
            return JsonResponse(context)
        except UserInformation.DoesNotExist:
            return Response({"message": "Profile not found"}, status=HTTP_204_NO_CONTENT)
        except TypeError as e:
            raise e


class GetProfileFullDocumentView(APIView):
    queryset = UserInformation.objects.all()
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, uid):
        is_html = False
        try:
            ui = self.queryset.get(Q(upload_by=request.user) | Q(resumes__purchased_by=request.user), profileId=uid)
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
                    if counter == len(images) - 1 and is_html:
                        continue

                    with open(tmp_image.name, "rb") as img_file:
                        image_bytes = img_file.read()
                        image_base64 = base64.b64encode(image_bytes).decode('utf-8')
                        context[f"page_{counter}"] = image_base64
                        counter += 1
                        os.unlink(tmp_image.name)
            return JsonResponse(context)
        except UserInformation.DoesNotExist:
            return Response({"message": "Profile not found"}, status=HTTP_204_NO_CONTENT)
        except TypeError as e:
            raise e


class TopSellingResume(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, most=False):
        user = request.user
        resume = UserInformation.objects.filter(upload_by=user).order_by("-coin_earned").annotate(
            average_rating=Avg('resume_ratings__rating')).order_by('-average_rating')[:10]
        if most:
            resume = [resum for resum in resume[:10] if resum.coin_earned > 0]
        else:
            resume = [resum for resum in resume[::-1][:10] if resum.coin_earned > 0]
        return Response(DetailResumeSerializer(instance=resume, many=True).data, status=200)


class RateResumeView(ModelViewSet):
    queryset = ResumeRating.objects.all()
    serializer_class = ResumeRatingSerializer
    authentication_classes = [JwtCustomAuthentication]
    pagination_class = LimitOffsetPagination
    max_limit = 10
    http_method_names = ["post"]

    def create(self, request, *args, **kwargs):
        request.data["user"] = request.user.pk
        instance = super().create(request, *args, **kwargs)
        resumeId = request.data.get("resume")
        resume = UserInformation.objects.get(profileId=resumeId)
        average_rating = resume.resume_ratings.aggregate(Avg('rating'))['rating__avg']
        resume.resume_rating = average_rating
        resume.save()
        if resume.resume_ratings.count() > 100:
            average_rating = resume.resume_ratings.aggregate(Avg('rating'))['rating__avg']
            profile_rating = ProfileRatingAmount.objects.filter(min_value__lte=average_rating,
                                                                max_value__lte=average_rating).first()
            resume.resume_price *= profile_rating.cent
            resume.save()
        return instance


class ResumeDeleteView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def delete(self, request, profile_id):
        user = request.user

        if user.sub_user_type not in [3, 4]:
            raise PermissionDenied("You are not allowed to delete resume")

        user_info = get_object_or_404(
            UserInformation,
            profileId=profile_id,
            owned_by=user,
            is_deleted=False
        )

        user_info.is_deleted = True
        user_info.deleted_on = timezone.now()
        user_info.save(update_fields=["is_deleted", "deleted_on"])

        return Response(
            {
                "message": "Resume deleted successfully",
                "profileId": str(profile_id)
            },
            status=status.HTTP_200_OK
        )

    def get(self, request):
        user = request.user

        if user.sub_user_type not in [3, 4]:
            raise PermissionDenied("You are not allowed to view resumes")

        resumes = UserInformation.objects.filter(
            owned_by=user,
            is_deleted=False
        ).values(
            "profileId",
            "first_name",
            "last_name",
            "email",
            "mobile",
            "city",
            "state",
            "resume_rating",
            "updated"
        )

        return Response(
            {
                "count": resumes.count(),
                "results": resumes
            },
            status=status.HTTP_200_OK
        )
