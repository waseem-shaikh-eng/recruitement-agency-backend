from datetime import timedelta

from DocumentExtraction.helpers import get_network_value
from Invoice.Serializers import DetailSerializer
from Job.models import *
from DocumentExtraction.views import *
from rest_framework.permissions import IsAuthenticated
from genesisrecurit.JwtAuthentication import JwtCustomAuthentication
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.status import *
from django.utils import timezone
from django.db.models import Count, Sum
from Invoice.models import Invoice
from .helper import prepare_graph
from rest_framework.pagination import LimitOffsetPagination


class JobCard(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        total_job_response = JobApplied.objects.filter(job__company_name__created_by=request.user)
        new_job_posted = JobListing.objects.filter(company_name__created_by=request.user, posted__lte=timezone.now(),
                                                   posted__gt=timezone.now() - timezone.timedelta(days=30))
        job_open = JobListing.objects.filter(company_name__created_by=request.user, posted__lte=timezone.now(),
                                             posted__gt=timezone.now() - timezone.timedelta(days=30), job_post_status=1)
        resume_uploaded = UserInformation.objects.filter(upload_by=request.user, updated__lte=timezone.now(),
                                                         updated__gt=timezone.now() - timezone.timedelta(days=30))
        public_resume_uploaded = UserInformation.objects.filter(upload_by=request.user, marked_public=True)

        wallet = Wallet.objects.filter(user = request.user)

        context = {
            "new_job_posted": new_job_posted.count(),
            "resume_uploaded": resume_uploaded.count(),
            "public_resume_uploaded": public_resume_uploaded.count(),
            "coin": request.user.talentru_coin,
            "job_open": job_open.count(),
            "total_job_response": total_job_response.count(),
            "tat": wallet.get_total_tats(),
        }
        return Response(context, status=HTTP_200_OK)


class DashboardApi(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        coin = get_network_value()
        resume = UserInformation.objects.filter(upload_by=request.user).order_by("-coin_earned")
        avg = resume.aggregate(average=Avg('coin_earned')).get("average")
        most_resume = resume[:10]
        least_resume = resume[::-1][:10]
        most_total, least_earned = 0, 0
        for resume in most_resume:
            if resume.coin_earned > avg:
                most_total += resume.coin_earned
        for resume in least_resume:
            if resume.coin_earned < avg:
                least_earned += resume.coin_earned
        transaction_count = Invoice.objects.filter(resume__upload_by=request.user, billing_date__date = timezone.now().date()).count()
        wallet = Wallet.objects.get(user = user)

        return Response({
            "talent_access_token":wallet.current_balance,
            "talent_transaction_token": wallet.current_balance * coin,
            "network_multiplier": coin,
            "transaction_count": transaction_count,
            "top_tat_earners": most_total,
            "least_tat_earners": least_earned
        }, status= HTTP_200_OK)




class SingleUserDashboard(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        job_applied = JobApplied.objects.filter(applied_by=request.user).count()
        return Response({'total_job': job_applied}, status=HTTP_200_OK)


class AccountStatistics(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        new_job = JobApplied.objects.filter(job__company_name__created_by=request.user, applied_on__lte=timezone.now(),
                                            applied_on__gt=timezone.now() - timezone.timedelta(days=10),
                                            job__job_post_status=1).values('job__company_name__city',
                                                                           'job__job_name').annotate(
            dcount=Count('job'))
        return Response(new_job, status=HTTP_200_OK)

class LeastRatedProfile(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        resume = UserInformation.objects.filter(upload_by=request.user, resume_rating__gt=0, resume_rating__lte=2).order_by("-resume_rating")[:10]
        return Response(ResumeSearchSerializer(resume, many=True).data, status=HTTP_200_OK)

class MostRatedProfile(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        resume = UserInformation.objects.filter(upload_by=request.user).order_by("resume_rating")[:10]
        return Response(ResumeSearchSerializer(resume, many=True).data, status=HTTP_200_OK)

class MostCoinedProfile(ModelViewSet):
    queryset = UserInformation.objects.filter(coin_earned__gt=0).order_by("-coin_earned")
    serializer_class = ResumeSearchSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    pagination_class = LimitOffsetPagination

    def get_queryset(self):
        return self.queryset.filter(upload_by=self.request.user)


class LeastCoinedProfile(ModelViewSet):
    queryset = UserInformation.objects.filter(coin_earned__gt=0).order_by("coin_earned")
    serializer_class = ResumeSearchSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    pagination_class = LimitOffsetPagination

    def get_queryset(self):
        return self.queryset.filter(upload_by=self.request.user)


class InvoiceGraph(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        context = {"days": [], "expense": [], "earned": []}
        currtime = timezone.now().replace(microsecond=0, second=0)
        lastOneMonth = [currtime - timedelta(days=30), currtime]
        expense = Invoice.objects.filter(billing_date__range=lastOneMonth, purchased_by=user).extra(
            select={"day": "date_trunc('day', billing_date)"}).values("day").annotate(total=Sum("pricing"))
        earning = Invoice.objects.filter(billing_date__range=lastOneMonth, resume__upload_by = user).extra(
            select={"day": "date_trunc('day', billing_date)"}).values("day").annotate(total=Sum("pricing"))
        context = prepare_graph(expense, earning)
        return Response(context, status=HTTP_200_OK)
