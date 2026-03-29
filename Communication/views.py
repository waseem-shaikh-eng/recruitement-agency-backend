from _socket import gaierror

from Authentication.models import UserDetails
from .models import *
from .Serializers import *
from rest_framework.permissions import IsAuthenticated
from genesisrecurit.JwtAuthentication import JwtCustomAuthentication
from rest_framework.viewsets import ModelViewSet
from genesisrecurit.helper import *
from rest_framework.exceptions import PermissionDenied, APIException
from rest_framework.status import HTTP_405_METHOD_NOT_ALLOWED
from Job.models import SMSTemplate, JobTemplate
from django.db import transaction


class UnableToSend(APIException):
    status_code = HTTP_405_METHOD_NOT_ALLOWED
    default_detail = ('Unable to send email',)
    default_code = 'unable to send'


class SMTPServerView(ModelViewSet):
    queryset = SMTPServer.objects.all()
    serializer_class = SMTPSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    lookup_field = 'uid'

    def get_queryset(self):
        return self.queryset.filter(user=self.request.user)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['user'] = request.user.pk
        instance = super(SMTPServerView, self).create(request, *args, **kwargs)
        uid = instance.data.get("uid")
        user = request.user
        user_details = UserDetails.objects.get_or_create(user=user)
        user_details = user_details[0]
        if not user_details.email_api:
            smtp = self.queryset.get(uid=uid)
            user_details.email_api = smtp
            user_details.able_to_sent_email = True
            user_details.save()
        return instance


class SMSServer(ModelViewSet):
    queryset = SMSServer.objects.all()
    serializer_class = SMSSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    lookup_field = 'uid'

    def get_queryset(self):
        return self.queryset.filter(user=self.request.user)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['user'] = request.user.pk
        instance = super(SMSServer, self).create(request, *args, **kwargs)
        uid = instance.data.get("uid")
        user = request.user
        user_details = UserDetails.objects.get_or_create(user = user)
        user_details = user_details[0]
        if not user_details.sms_api:
            sms = self.queryset.get(uid = uid)
            user_details.sms_api = sms
            user_details.able_to_sent_sms = True
            user_details.save()
        return instance


class SendEmail(ModelViewSet):
    queryset = SentEmail.objects.all()
    serializer_class = SentEmailSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    http_method_names = ['post']
    lookup_field = 'uid'

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request_user = request.user
        request.data['user'] = request_user.pk
        resume = request.data['resume']
        resume = UserInformation.objects.get(profileId=resume)
        instance = super(SendEmail, self).create(request, *args, **kwargs)
        context = {**request.data}
        user_detail = request_user.user_details
        if not user_detail.able_to_sent_email or not user_detail.email_api:
            raise PermissionDenied({'message': 'you don\'t have permission to send email'})
        elif user_detail.email_per_day <= 0:
            raise PermissionDenied({'message': 'your limit has exceed'})
        try:
            mail_response = send_email_dynamic(user_detail.email_api, context['to'], context['subject'], context['body'])
            if not mail_response == 1:
                raise UnableToSend({'message': 'Email sending request fail'})
        except gaierror as e:
            raise UnableToSend({"message": e.strerror})
        resume.last_email_sent = timezone.now()
        resume.email_sent = True
        resume.save()
        return instance


class SendSMS(ModelViewSet):
    queryset = SentSMS.objects.all()
    serializer_class = SentSMSSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    http_method_names = ['post']

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request_user = request.user
        request.data['user'] = request_user.uid
        instance = super(SendSMS, self).create(request, *args, **kwargs)
        context = {**request.data}
        user_detail = request_user.userdetails_user_details
        if not user_detail.able_to_sent_sms or not user_detail.sms_api:
            raise PermissionDenied({'message': 'you don\'t have permission to send email'})
        elif user_detail.sms_per_day <= 0:
            raise PermissionDenied({'message': 'your limit has exceed'})
        if user_detail.sms_api.api_provider == 'twilio':
            send_sms_by_twillio(user_detail.sms_api, context['to'], context['body'])
        if user_detail.sms_api.api_provider == 'plivo':
            send_sms_by_plivo(user_detail.sms_api, context['to'], context['body'])
        return instance
