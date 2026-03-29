from django.db import models
from django.utils import timezone
from Authentication.models import User, setSuperUser
import uuid


class BaseModel(models.Model):
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="%(class)s_created_by")
    modified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="%(class)s_modified_by")
    created_at = models.DateTimeField(default=timezone.now)
    modified_at = models.DateTimeField(default=timezone.now)
    class Meta:
        abstract = True


class skill(BaseModel):
    name = models.CharField(max_length=255)
    parent = models.ForeignKey(to='skill', on_delete=models.CASCADE, blank=True, null=True)

    def __str__(self):
        return self.name


class BlockDomain(BaseModel):
    domain = models.CharField(max_length=100, db_column="Domain")
    date = models.DateTimeField(timezone.now, null=True, blank=True, db_column="Date")
    userwhoadded = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, db_column="Userwhoadded")

    def __str__(self):
        return self.domain


class BlockKeyword(BaseModel):
    keyword = models.CharField(max_length=100, db_column="Keyword")

    def __str__(self):
        return self.keyword


class CountryAndState(BaseModel):
    country = models.ForeignKey('self', on_delete=models.SET_NULL, blank=True, null=True)
    name = models.CharField(max_length=50)
    abbreviation = models.CharField(max_length=3)

    def __str__(self):
        return self.name


class Zipcode(BaseModel):
    zip = models.CharField(max_length=7, null=True, db_index=True)
    city = models.CharField(max_length=50, null=True)
    state = models.CharField(max_length=2, null=True)
    areacode = models.IntegerField(default=0, blank=True, null=True, db_index=True)
    lat = models.FloatField(default=0.0, null=True)
    long = models.FloatField(default=0.0, null=True)

    def __str__(self):
        return f"{self.city}, {self.state}, {self.zip}, {self.areacode}"

    def to_dict(self):
        return {
            "name": f"{self.city} {self.state}",
            "zipcode": self.zip,
            "location": [self.lat, self.long]
        }


class Streetab(BaseModel):
    streetab = models.CharField(max_length=10)

    def __str__(self):
        return self.streetab


class WorkAuthorizationStatus(BaseModel):
    code = models.CharField(max_length=50)
    data = models.CharField(max_length=255)

    def __str__(self):
        return self.code


class Experience(BaseModel):
    keyword = models.CharField(max_length=255)

    def __str__(self):
        return self.keyword


class PrepositionBlock(BaseModel):
    prepositions = models.CharField(max_length=255)

    def __str__(self):
        return self.prepositions


class Metro(BaseModel):
    metro = models.CharField(max_length=200)
    zip = models.TextField()

    def __str__(self):
        return self.metro


class Company(BaseModel):
    name = models.CharField(max_length=250)

    def __str__(self):
        return self.name


class SkillType(BaseModel):
    types = models.CharField(max_length=200)
    skill = models.CharField(max_length=200)

    def __str__(self):
        return self.types


class SkillMatch(BaseModel):
    name = models.CharField(max_length=250)

    def __str__(self):
        return self.name


class Industry(BaseModel):
    name = models.CharField(max_length=250)

    def __str__(self):
        return self.name


class IndustrySector(BaseModel):
    name = models.CharField(max_length=250)

    def __str__(self):
        return self.name


class Education(BaseModel):
    name = models.CharField(max_length=255)

    def __str__(self):
        return self.name


class JobTitle(BaseModel):
    name = models.CharField(max_length=255)

    def __str__(self):
        return self.name


class WorkSector(BaseModel):
    name = models.CharField(max_length=255)

    def __str__(self):
        return self.name


class CompanyDisplayName(BaseModel):
    name = models.CharField(max_length=255)

    def __str__(self):
        return self.name


class CoinsPerMillion(BaseModel):
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    resume_permillion = models.IntegerField(default=1)
    cent = models.FloatField(default=0.10)

    def get_million(self):
        return self.resume_permillion * self.cent


class ProfileRatingAmount(BaseModel):
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    min_value = models.FloatField(default=4.5)
    max_value = models.FloatField(default=5)
    cent = models.FloatField(default=0.10)


class TransactionValue(BaseModel):
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    min_value = models.BigIntegerField(default=5)
    max_value = models.BigIntegerField(default=5)
    cent = models.FloatField(default=0.10)

    def __str__(self):
        return f"{self.min_value} -> {self.max_value}"


class Position(BaseModel):
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    name = models.CharField(max_length=250)

    def __str__(self):
        return self.name


class KeywordExclusion(BaseModel):
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    name = models.CharField(max_length=255)

    def __str__(self):
        return self.name

class EmailList(BaseModel):
    domain = models.CharField(max_length=100)

    def __str__(self):
        return self.domain
