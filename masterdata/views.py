from django.views import View
from django.http import HttpResponse, JsonResponse
import json
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.db.models import Q
from rest_framework.viewsets import ModelViewSet
from .Serializers import *
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter
from rest_framework.status import *
from rest_framework.response import Response
from rest_framework.generics import ListAPIView
from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination
from django_filters import rest_framework as filters
from rest_framework.exceptions import PermissionDenied
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import IsAuthenticated
from django.views.decorators.cache import cache_page



class StandardResultsSetPagination(PageNumberPagination):
    page_size = 100
    page_size_query_param = 'page_size'
    max_page_size = 1000


@method_decorator(csrf_exempt, name='dispatch')
class WorkAuthorization(View):

    @cache_page(60*60)
    def get(self, request):
        work = list(WorkAuthorizationStatus.objects.values('data', 'code'))
        return JsonResponse(json.dumps(work), safe=False)

    def post(self, request):
        body = request.POST
        work = WorkAuthorizationStatus(code=body['code'], data=body['data'])
        work.save()
        return HttpResponse("Data updated")


class blockKeyword(View):

    @cache_page(60 * 60)
    def get(self, request):
        keyword = BlockKeyword.objects.all().defer('id').values_list('keyword', flat=True)
        print(keyword)
        return HttpResponse(','.join(keyword))


class CityName(View):

    @cache_page(60 * 60)
    def get(self, request):
        city = list(Zipcode.objects.all().values_list('city', flat=True).distinct())
        return HttpResponse(','.join(city))


class GetLocationAltitude(ListAPIView):
    queryset = Zipcode.objects.all()
    serializer_class = ZipcodeSerializer

    @cache_page(60 * 60)
    def get_queryset(self):
        list_query = []
        for x in self.request.data['data']:
            data = x.strip().split(',')
            query = self.queryset.filter(Q(city__in=data[0].strip(), state__icontains=data[1].strip()) | Q(
                state__icontains=data[1].strip())).distinct('state')
            if query:
                list_query.append(query.values_list('id', flat=True))
        return self.queryset.filter(id__in=list_query)

    def post(self, requests, *args, **kwargs):
        return self.list(requests, *args, **kwargs)


class SkillSet(View):

    @cache_page(60 * 60)
    def get(self, request):
        skills = list(skill.objects.all().values_list('name', flat=True).distinct())
        return HttpResponse(','.join(skills))


class WorkAuthView(View):

    @cache_page(60 * 60)
    def get(self, request):
        work = WorkAuthorizationStatus.objects.values_list('code', flat=True).distinct()
        return HttpResponse(','.join(work))


class City(View):

    @cache_page(60 * 60)
    def get(self, request):
        zipcode = list(Zipcode.objects.values_list('city', flat=True).distinct())
        state = list(CountryAndState.objects.values_list('name', flat=True).distinct())
        zipcode.extend(state)
        zipcode = list(set(zipcode))

        return JsonResponse(json.dumps(zipcode), safe=False)


class ExperienceView(View):

    @cache_page(60 * 60)
    def get(self, request):
        experience = Experience.objects.values_list('keyword', flat=True).distinct()
        return HttpResponse(','.join(experience))


class SkillSetView(ModelViewSet):
    queryset = skill.objects.all().order_by("created_at")
    serializer_class = SkillSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter]
    authentication_classes = [JWTAuthentication]
    filterset_fields = ['parent__name']
    search_fields = ['parent__name']
    lookup_field = "id"

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    def get_queryset(self):
        keyword = self.request.query_params.get("my_keyword")
        if keyword == "true":
            return self.queryset.filter(created_by = self.request.user)
        return self.queryset.filter(created_by__is_superuser = True)

    def create(self, request, *args, **kwargs):
        keyword_count = self.queryset.filter(parent__id=request.data.get("parent"), created_by = self.request.user).count()
        if keyword_count >= 8:
            raise PermissionDenied({"message": "You cannot create more than 10 words"})
        request.data["created_by"] = request.user.pk
        request.data["updated_by"] = request.user.pk
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        request.data["updated_by"] = request.user.pk
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.skill_set.exists() or instance.created_by != request.user:
            raise PermissionDenied("This field has Child data you cannot delete this")
        return super().destroy(request, *args, **kwargs)


@method_decorator(cache_page(60*60), name='dispatch')
class AllSkillSet(ListAPIView):
    queryset = skill.objects.all()
    serializer_class = SkillSerializer
    pagination_class = None


class SkillSetPaginationView(ModelViewSet):
    queryset = skill.objects.all()
    # serializer_class = SkillGetSerializer
    pagination_class = StandardResultsSetPagination
    filter_backends = [SearchFilter]
    search_fields = ['^name', '^parent__name']

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class blockKeywordView(ModelViewSet):
    queryset = BlockKeyword.objects.all()
    serializer_class = BlockKeywordSerializer
    authentication_classes = [JWTAuthentication]

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        request.data["created_by"] = request.user.pk
        request.data["updated_by"] = request.user.pk
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        request.data["updated_by"] = request.user.pk
        return super().update(request, *args, **kwargs)


class CityNameDetailView(ModelViewSet):
    queryset = Zipcode.objects.all()
    serializer_class = ZipcodeSerializer
    filter_backends = [SearchFilter]
    search_fields = ['^zip']

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class CountryAndStateView(ModelViewSet):
    queryset = CountryAndState.objects.all()
    serializer_class = CountryAndStateSerializer
    filter_backends = [SearchFilter]
    search_fields = ['^name']

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class WorkAuthorizationView(ModelViewSet):
    queryset = WorkAuthorizationStatus.objects.all()
    serializer_class = WorkAuthorizationStatusSerializer


class WorkAuthAPIView(ModelViewSet):
    queryset = WorkAuthorizationStatus
    serializer_class = WorkAuthorizationStatusSerializer

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        return self.queryset.objects.values_list('code', flat=True).distinct()


class CityView(ModelViewSet):
    queryset = Zipcode.objects.all().distinct('city')
    serializer_class = CityNameSerializer
    filter_backends = [SearchFilter, DjangoFilterBackend]
    search_fields = ['^city']
    filterset_fields = ['city']

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class CityFilter(filters.FilterSet):
    city = filters.CharFilter(field_name="city", lookup_expr='istartswith')

    class Meta:
        model = Zipcode
        fields = ['city']


class CityNameView(ModelViewSet):
    queryset = Zipcode.objects.all().distinct('city', 'state')
    serializer_class = CityNameSerializer
    filter_backends = [SearchFilter, DjangoFilterBackend]
    search_fields = ['^city']
    filterset_class = CityFilter

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class ExperienceModelView(ModelViewSet):
    queryset = Experience.objects.all()
    serializer_class = ExperienceSerializer

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class PrepositionView(ModelViewSet):
    queryset = PrepositionBlock.objects.all()
    serializer_class = PrepositionBlockSerializer

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class blockDomainView(ModelViewSet):
    queryset = BlockDomain.objects.all()
    serializer_class = blockDomainSerializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        request.data["userwhoadded"] = request.user.pk
        request.data["created_by"] = request.user.pk
        request.data["updated_by"] = request.user.pk
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        request.data["updated_by"] = request.user.pk
        return super().update(request, *args, **kwargs)

    def get_queryset(self):
        return self.queryset.filter(userwhoadded=self.request.user)


class MetroView(ModelViewSet):
    queryset = Metro.objects.all()
    serializer_class = MetroSerializer
    filter_backends = [SearchFilter]
    search_fields = ["metro"]

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class CompanyView(ModelViewSet):
    queryset = Company.objects.all()
    serializer_class = CompanySerializer

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class SkillTypeView(ModelViewSet):
    queryset = SkillType.objects.all()
    serializer_class = SkillTypeSerializer

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class SkillMatchView(ModelViewSet):
    queryset = SkillMatch.objects.all()
    serializer_class = SkillMatchSerializer

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class SkillSetTypeView(APIView):
    queryset = SkillType.objects.all()
    serializer_class = SkillTypesSerializer

    @cache_page(60 * 60)
    def get(self, request):
        listing = self.queryset.values_list('types', flat=True).distinct()
        return Response({"skill_type": listing}, status=HTTP_200_OK)


class IndustryView(ModelViewSet):
    queryset = Industry.objects.all()
    serializer_class = IndustrySerializer

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class IndustrySectorView(ModelViewSet):
    queryset = IndustrySector.objects.all()
    serializer_class = IndustrySerializer

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class EducationView(ModelViewSet):
    queryset = Education.objects.all()
    serializer_class = EducationSerializer

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class JobTitleView(ModelViewSet):
    queryset = JobTitle.objects.all()
    serializer_class = JobTitleSerializer

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class WorkSectorView(ModelViewSet):
    queryset = WorkSector.objects.all()
    serializer_class = WorkSectorSerializer

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class CompanyDisplayNameView(ModelViewSet):
    queryset = CompanyDisplayName.objects.all()
    serializer_class = CompanyDisplayNameSerializer

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class CoinsPerMillionView(ModelViewSet):
    queryset = CoinsPerMillion.objects.all()
    serializer_class = CoinsPerMillionSerializer

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class KeywordExclusionView(ModelViewSet):
    queryset = KeywordExclusion.objects.all()
    serializer_class = KeywordExclusionSerializer

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    def create(self, request, *args, **kwargs):
        request.data["created_by"] = request.user.pk
        request.data["updated_by"] = request.user.pk
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        request.data["updated_by"] = request.user.pk
        return super().update(request, *args, **kwargs)


class EmailListView(ModelViewSet):
    queryset = EmailList.objects.all()
    serializer_class = EmailListSerializer
    authentication_classes = [JWTAuthentication]

    @method_decorator(cache_page(60*60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        request.data["created_by"] = request.user.pk
        request.data["updated_by"] = request.user.pk
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        request.data["updated_by"] = request.user.pk
        return super().update(request, *args, **kwargs)
