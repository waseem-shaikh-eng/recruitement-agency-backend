from datetime import timedelta

from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import IsAuthenticated

from Authentication.models import setSuperUser
from DocumentExtraction.models import TotalCalculation
from Wallet.models import Wallet
from genesisrecurit.JwtAuthentication import JwtCustomAuthentication
from .models import *
from .Serializers import *
from rest_framework.exceptions import ValidationError, NotAcceptable, PermissionDenied
from rest_framework.response import Response
from rest_framework.status import *
from DocumentExtraction.Serializers import ResumeSerializer
from rest_framework.generics import ListAPIView
from django.db import transaction


class InvoiceView(ModelViewSet):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = InvoiceSerializer
    queryset = Invoice.objects.all()
    lookup_field = 'uid'

    def get_queryset(self):
        return self.queryset.filter(purchased_by=self.request.user)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        wallet = request.data.get("wallet")
        super_user = setSuperUser()
        resume = None
        obj = TotalCalculation.objects.all().first()
        platform = obj.platform_charges
        super_wallet = Wallet.objects.get(user=super_user)
        user = request.user
        buyerWallet = Wallet.objects.get(user=user)
        try:
            value = getattr(buyerWallet, wallet)
        except AttributeError as e:
            raise PermissionDenied({"message": "value not found"})
        invoices = Invoice.objects.filter(purchased_by=request.user, expiry__gte=timezone.now() - timedelta(days=7), expiry__lte=timezone.now() - timedelta(days=3))
        review_pending = 0
        for invoice in invoices:
            rr_count = invoice.resume.resume_ratings.filter(user=request.user).count()
            if not rr_count:
                review_pending += 1
        if review_pending >= 5:
            raise PermissionDenied({"message": "You have recently rented 5 profiles. To rent more profiles, please provide feedback on at least 7 of the profiles listed below\n\n\nClick the button below to submit your feedback:"})
        if request.data.get('resume'):
            try:
                resume = UserInformation.objects.get(profileId=request.data['resume'])
                exist = Invoice.objects.filter(resume__profileId=request.data['resume'], purchased_by=user.uid)
                if exist.exists():
                    return Response({'resume': ResumeSerializer(resume).data}, status=HTTP_201_CREATED)
            except UserInformation.DoesNotExist:
                raise ValidationError({"resume": "invalid uid"})
            if value < resume.resume_price:
                raise PermissionDenied({'message': "You have insufficient balance"})
            request.data['purchased_by'] = request.user.uid
            request.data["pricing"] = resume.resume_price
        price = request.data["pricing"]
        setattr(buyerWallet, wallet, value - price)
        buyerWallet.expense += price
        buyerWallet.save()
        total = price * (platform / 100)
        super_wallet.current_balance += total
        super_wallet.save()
        owner_earned = price - total
        resume.coin_earned += owner_earned
        resume.save()
        ownerWallet = Wallet.objects.get(user=resume.owned_by)
        ownerWallet.current_balance += owner_earned
        ownerWallet.save()
        request.data["pricing"] = price
        super(InvoiceView, self).create(request, *args, **kwargs)
        return Response({'resume': ResumeSerializer(resume).data}, status=HTTP_201_CREATED)


class InvoiceListView(ModelViewSet):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = InvoiceListSerializer
    queryset = Invoice.objects.all().order_by('-billing_date')
    lookup_field = 'url'
    http_method_names = ['get']

    def get_queryset(self):
        return self.queryset.filter(purchased_by=self.request.user, expiry__gt=timezone.now())

    def create(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        return super(InvoiceListView, self).create(request, *args, **kwargs)


class GetAllInvoice(ListAPIView):
    queryset = Invoice.objects.all().order_by('-billing_date')
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = GetAllInvoice
