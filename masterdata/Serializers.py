from .models import *
from rest_framework import serializers


class SkillNameSerializer(serializers.ModelSerializer):
    class Meta:
        model = skill
        fields = ['name']


class SkillSerializer(serializers.ModelSerializer):
    parent = serializers.SlugRelatedField(slug_field="id", queryset=skill.objects.all(), required=False)
    parent_skill = serializers.SlugRelatedField(slug_field="name", read_only=True, source="parent")

    class Meta:
        model = skill
        fields = '__all__'


class DomainSerializer(serializers.ModelSerializer):
    class Meta:
        model = BlockDomain
        fields = '__all__'


class BlockKeywordSerializer(serializers.ModelSerializer):
    class Meta:
        model = BlockKeyword
        fields = '__all__'


class CountryAndStateSerializer(serializers.ModelSerializer):
    country = serializers.SlugRelatedField(slug_field="id", queryset=CountryAndState.objects.all())

    class Meta:
        model = CountryAndState
        fields = '__all__'


class CityNameSerializer(serializers.ModelSerializer):
    class Meta:
        model = Zipcode
        fields = ['city', 'state']


class ZipcodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Zipcode
        fields = '__all__'


class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Zipcode
        fields = ['lat', 'long']


class StreetabSerializers(serializers.ModelSerializer):
    class Meta:
        model = Streetab
        fields = '__all__'


class WorkAuthorizationStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkAuthorizationStatus
        fields = '__all__'


class ExperienceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Experience
        fields = '__all__'


class PrepositionBlockSerializer(serializers.ModelSerializer):
    class Meta:
        model = PrepositionBlock
        fields = '__all__'


class blockDomainSerializer(serializers.ModelSerializer):

    class Meta:
        model = BlockDomain
        fields = '__all__'


class MetroSerializer(serializers.ModelSerializer):
    class Meta:
        model = Metro
        fields = '__all__'


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = '__all__'


class IndustrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Industry
        exclude = ['id']


class IndustrySectorSerializer(serializers.ModelSerializer):
    class Meta:
        model = IndustrySector
        exclude = ['id']


class SkillTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = SkillType
        exclude = ['id']


class SkillTypesSerializer(serializers.ModelSerializer):
    class Meta:
        model = SkillType
        exclude = ['id']


class SkillMatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = SkillMatch
        exclude = ['id']


class EducationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Education
        exclude = ['id']


class JobTitleSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobTitle
        exclude = ['id']


class WorkSectorSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkSector
        exclude = ['id']


class CompanyDisplayNameSerializer(serializers.ModelSerializer):
    class Meta:
        model = CompanyDisplayName
        exclude = ['id']

class CoinsPerMillionSerializer(serializers.ModelSerializer):

    class Meta:
        model = CoinsPerMillion
        exclude = ['id']

class KeywordExclusionSerializer(serializers.ModelSerializer):

    class Meta:
        model = KeywordExclusion
        exclude = ['id']

class EmailListSerializer(serializers.ModelSerializer):

    class Meta:
        model = EmailList
        exclude = ['id']
