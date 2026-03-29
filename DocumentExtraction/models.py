import hashlib

from django.contrib.postgres.indexes import GinIndex
from django.db import models
from psycopg2 import IntegrityError

from Authentication.models import User
from django.utils import timezone
import uuid
import os
from django.db.models import Q
from genesisrecurit.helper import date_difference, create_uuid, replace_data
import re
from django.db.models.signals import post_save, pre_save, post_delete
from django.dispatch import receiver
from django.db.models import Avg
from django.conf import settings
from masterdata.models import ProfileRatingAmount
from rest_framework.exceptions import ValidationError, APIException
from genesisrecurit.helper import Stack
from django.contrib.postgres.search import SearchVector, SearchQuery, SearchRank


class SuccessException(APIException):
    status_code = 200


class TotalCalculation(models.Model):
    current_unique_resume = models.PositiveBigIntegerField(default=0)
    platform_charges = models.FloatField(default=0)
    preferred_job = models.IntegerField(default=0)
    amount = models.IntegerField(default=9, verbose_name="Amount on Publish")

    def __str__(self):
        return f"{self.current_unique_resume} {self.platform_charges} {self.amount}"


def setSuperUser():
    user = User.objects.filter(is_superuser=True).first()
    return user


def path_and_rename(instance, filename):
    upload_to = 'resume'
    ext = filename.split('.')[-1]
    if instance.profileId:
        filename = '{}.{}'.format(instance.profileId, ext)
    else:
        raise ValidationError({"profileId": "Profile id not generated"})
    return os.path.join(upload_to, filename)


class SearchManager(models.QuerySet):
    def search(self, **kwargs):
        # ----- REQUIRED -----
        query = kwargs.get("query", None)
        if not query:
            raise ValidationError({"query": "query field required"})

        # control params (NOT real model fields)
        skill_set = kwargs.pop("skill_set", None)
        user = kwargs.pop("user", None)
        public = kwargs.pop("public", None)
        exclude = kwargs.pop("exclude", False)

        # ----- BUILD QUERY STRING WITH OPERATORS -----
        # e.g. "Python AND Java"
        full_query = query.strip()

        # add skills as OR block:  (query) OR (skill1 OR skill2)
        if skill_set:
            skills_expr = " OR ".join(skill_set)
            if full_query:
                full_query = f"({full_query}) OR ({skills_expr})"
            else:
                full_query = skills_expr

        full_query = re.sub(r"\s+", " ", full_query).strip()
        if not full_query:
            raise ValidationError({"query": "query must contain at least one term"})

        # ----- FULL-TEXT SEARCH -----
        vector = SearchVector("template_data")
        search_query = SearchQuery(full_query, search_type="websearch")

        # 1) build tsvector field
        qs = self.annotate(search=vector)

        # 2) FILTER using the query (THIS is what you were missing)
        qs = qs.filter(search=search_query)

        # 3) RANK using the same vector + query
        qs = qs.annotate(rank=SearchRank(models.F("search"), search_query))

        # only keep matching rows with positive rank
        qs = qs.filter(rank__gt=0)

        # ----- USER / PUBLIC LOGIC -----
        if user and exclude:
            qs = qs.exclude(upload_by=user)
        elif user and not exclude:
            qs = qs.filter(upload_by=user)

        # if you actually have a "public" flag, filter here:
        # if public:
        #     qs = qs.filter(marked_public=True)

        qs = qs.order_by("-rank")

        # ----- APPLY NORMAL FILTERS -----
        # whatever is left in kwargs = real filters: status, work_status, etc.
        search_params = kwargs

        # if you have a helper:
        return self.filtered_query(search_params, qs)
    def filtered_query(self, search_params, query):

        if search_params.get('zipcode') and search_params.get('zipcode') != "":
            query_data = query.filter(Q(last_job_Zipcode=search_params.get('zipcode')) | Q(
                with_mobile_zipcode=search_params.get('zipcode')) | Q(
                Zipcode=search_params.get('zipcode')))
            if query_data:
                query = query_data
            else:
                return query_data

        if search_params.get('city') and search_params.get('city') != "":
            query_data = query.filter(
                Q(last_job_city=search_params.get('city')) | Q(with_mobile_city=search_params.get('city')) | Q(
                    city=search_params.get('city')))
            if query_data:
                query = query_data
            else:
                return query_data

        if search_params.get('metroCity') and search_params.get('metroCity') != "":
            query_params = re.split(r'[`!@#$%^&*()_+\-=\[\]{};\':"\\|,.<>\/?~]', search_params.get('metroCity'))
            q = Q()
            for zip in query_params:
                q |= Q(last_job_state=zip) | Q(
                    with_mobile_state=zip) | Q(
                    state=zip)
            query_data = query.filter(q)
            if query_data:
                query = query_data
            else:
                return query_data

        if search_params.get('days') and search_params.get('days') != "":
            query_data = query.filter(
                updated__range=[date_difference(search_params.get('days'), 'days'), timezone.now()])
            if query_data:
                query = query_data
            else:
                return query_data

        if search_params.get('work_auth') and search_params.get('work_auth') != "":
            query_params = re.split(r'[`!@#$%^&*()_+\-=\[\]{};\':"\\|,.<>\/?~]', search_params['work_auth'])
            q = Q()
            for merchant in query_params:
                q |= Q(template_data__icontains=merchant)
            query_data = query.filter(q)
            if query_data:
                query = query_data
            else:
                return query_data

        if search_params.get('relocation') and search_params.get('relocation') != "":
            query_data = query.filter(relocate=search_params.get('relocation'))
            if query_data:
                query = query_data
        if search_params.get('travel') and search_params.get('travel') != "":
            query_data = query.filter(willingnessToTravel=search_params.get('travel'))
            if query_data:
                query = query_data
            else:
                return query_data

        for result in query:
            memo = {
                "primary": dict(),
                "secondary": dict(),
            }
            d = re.split(" AND ", search_params.get('query'), flags=re.IGNORECASE)
            for search in d:
                search = search.strip().title()
                memo["primary"][search] = len(re.findall(search, result.template_data, flags=re.IGNORECASE))
                result.template_data = replace_data(search,
                                                    f"<b style=\"background-color:#0D9276;color:white;padding:3px;border-radius:2px\">{search}</b>",
                                                    result.template_data)
            if search_params.get("skill_set"):
                for search in search_params.get("skill_set"):
                    search = search.strip().title()
                    memo["secondary"][search] = len(re.findall(search, result.template_data, flags=re.IGNORECASE))
                    result.template_data = replace_data(search,
                                                        f"<b style=\"background-color:#FF9800;color:white;padding:3px;border-radius:2px\">{search}</b>",
                                                        result.template_data)
            result.search_data = memo
        return query



    def prepareSearchQuery(self, query):
        stack = Stack()
        s = ""
        data = []
        for i in query:
            if not stack.isEmpty() and i == " ":
                if len(s) > 0:
                    data.append(s.strip())
                    s = ""
                    continue
                else:
                    continue
            if i == "\"" and not stack.isEmpty():
                stack.push(i)
            elif i == "\"" and stack.top() == "\"":
                data.append(s.strip())
                s = ""
                stack.pop()
            elif i == " " and stack.top() == "\"":
                s += " "
                continue
            elif i == " ":
                data.append(s)
            else:
                s += i
        data.append(s.strip())
        return data

def safe_encode(value):
    return (value or "").encode("utf-8")

class UserInformation(models.Model):
    profileId = models.UUIDField(unique=True, editable=False, db_index=True)
    first_name = models.CharField(max_length=50, blank=True, null=True, db_index=True)
    last_name = models.CharField(max_length=50, blank=True, null=True, db_index=True)
    mobile = models.CharField(max_length=20, blank=True, null=True, db_index=True)
    secondary_mobile = models.CharField(max_length=20, blank=True, null=True, db_index=True)
    email = models.CharField(max_length=255, blank=True, null=True, db_index=True)
    secondary_email = models.CharField(max_length=255, blank=True, null=True, db_index=True)
    Zipcode = models.CharField(max_length=25, blank=True, null=True, db_index=True)
    city = models.CharField(max_length=25, blank=True, null=True, db_index=True)
    state = models.CharField(max_length=25, blank=True, null=True, db_index=True)

    work_location = models.TextField(blank=True, null=True)
    last_job_Zipcode = models.CharField(max_length=25, blank=True, null=True, db_index=True)
    last_job_city = models.CharField(max_length=25, blank=True, null=True, db_index=True)
    last_job_state = models.CharField(max_length=25, blank=True, null=True, db_index=True)
    with_mobile_zipcode = models.CharField(max_length=25, blank=True, null=True, db_index=True)
    with_mobile_city = models.CharField(max_length=25, blank=True, null=True, db_index=True)
    with_mobile_state = models.CharField(max_length=25, blank=True, null=True, db_index=True)
    address = models.CharField(max_length=250, blank=True, null=True, db_index=True)

    experience = models.TextField(blank=True, null=True)
    experience_years = models.TextField(blank=True, null=True)
    linkedInUrl = models.CharField(max_length=250, blank=True, null=True, db_index=True)
    work_status = models.CharField(max_length=250, blank=True, null=True, db_index=True)
    relocate = models.CharField(max_length=250, blank=True, null=True, db_index=True)
    security_clearance = models.CharField(max_length=250, blank=True, null=True, db_index=True)
    document_type = models.CharField(max_length=250, blank=True, null=True, db_index=True)

    technicalSkill = models.TextField(blank=True, null=True)
    original_data = models.TextField(blank=True, null=True)
    change_data = models.TextField(blank=True, null=True)
    template_data = models.TextField(blank=True, null=True)
    email_body = models.TextField(blank=True, null=True)

    resume_hash = models.CharField(max_length=64, blank=True)

    currentCareer = models.CharField(max_length=250, blank=True, null=True, db_index=True)
    selectedLocation = models.CharField(max_length=250, blank=True, null=True, db_index=True)
    targetJob = models.CharField(max_length=250, blank=True, null=True, db_index=True)
    willingnessToTravel = models.CharField(max_length=250, blank=True, null=True, db_index=True)
    occupation = models.CharField(max_length=250, blank=True, null=True, db_index=True)
    citizenship = models.CharField(max_length=250, blank=True, null=True, db_index=True)
    desired_salary = models.CharField(max_length=250, blank=True, null=True, db_index=True)
    desired_job = models.CharField(max_length=250, blank=True, null=True, db_index=True)
    desired_status = models.CharField(max_length=250, blank=True, null=True, db_index=True)

    industry = models.TextField(blank=True, null=True)
    industry_sector = models.TextField(blank=True, null=True)
    job_title = models.TextField(blank=True, null=True)
    company = models.TextField(blank=True, null=True)
    education = models.TextField(blank=True, null=True)
    skill_type = models.TextField(blank=True, null=True)
    skillMatch = models.TextField(blank=True, null=True)

    work_experience = models.CharField(max_length=250, blank=True, null=True, db_index=True)
    availability = models.CharField(max_length=250, blank=True, null=True, db_index=True)
    resume_rating = models.FloatField(default=0, db_index=True)
    reason = models.CharField(max_length=250, blank=True, db_index=True)

    upload_by = models.ForeignKey(User, on_delete=models.SET(setSuperUser), null=True, blank=True, db_index=True)
    upload_by_user = models.UUIDField(null=True, blank=True, db_index=True)
    owned_by = models.ForeignKey(User, on_delete=models.SET(setSuperUser), null=True, blank=True, related_name='owned_by', db_index=True)

    updated = models.DateTimeField(default=timezone.now, null=True, db_index=True)
    marked_public = models.BooleanField(default=False, db_index=True)
    marked_public_on = models.DateTimeField(default=timezone.now, db_index=True)
    version = models.IntegerField(default=1, db_index=True)

    file = models.FileField(upload_to=path_and_rename)
    objects = SearchManager.as_manager()
    resume_price = models.FloatField(default=9)
    search_data = models.JSONField(blank=True, null=True)
    coin_earned = models.PositiveBigIntegerField(default=0)
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_on = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            GinIndex(fields=['work_location'], name='work_location_trgm', opclasses=['gin_trgm_ops']),
            GinIndex(fields=['experience'], name='experience_trgm', opclasses=['gin_trgm_ops']),
            GinIndex(fields=['industry'], name='industry_trgm', opclasses=['gin_trgm_ops']),
            GinIndex(fields=['industry_sector'], name='industry_sector_trgm', opclasses=['gin_trgm_ops']),
            GinIndex(fields=['job_title'], name='job_title_trgm', opclasses=['gin_trgm_ops']),
            GinIndex(fields=['company'], name='company_trgm', opclasses=['gin_trgm_ops']),
            GinIndex(fields=['education'], name='education_trgm', opclasses=['gin_trgm_ops']),
            GinIndex(fields=['skill_type'], name='skill_type_trgm', opclasses=['gin_trgm_ops']),
            GinIndex(fields=['skillMatch'], name='skillMatch_trgm', opclasses=['gin_trgm_ops']),
            GinIndex(fields=['technicalSkill'], name='technicalSkill_trgm', opclasses=['gin_trgm_ops']),
            GinIndex(fields=['original_data'], name='original_data_trgm', opclasses=['gin_trgm_ops']),
            GinIndex(fields=['change_data'], name='change_data_trgm', opclasses=['gin_trgm_ops']),
            GinIndex(fields=['template_data'], name='template_data_trgm', opclasses=['gin_trgm_ops']),
            GinIndex(fields=['email_body'], name='email_body_trgm', opclasses=['gin_trgm_ops']),
        ]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def resume_status(self):
        for rating in ResumeRating:
            if self.resume_rating == rating[0]:
                return rating[1]
        return f"{ResumeRating[4][1]}"

    def save(self, *args, **kwargs):
        return super().save(*args, **kwargs)


CONTACT = (
    ('S', "SMS"),
    ('E', "EMAIL")
)


class ContactMethod(models.Model):
    resume = models.ForeignKey(UserInformation, on_delete=models.CASCADE)
    last_email_sent = models.DateTimeField(blank=True, null=True)
    last_sms_sent = models.DateTimeField(blank=True, null=True)
    contact_type = models.CharField(max_length=1, choices=CONTACT)
    send_by = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return self.resume.full_name()



@receiver(pre_save, sender=UserInformation)
def create_profileId(instance, **kwargs):
    model = instance.__class__
    if instance.profileId:
        return
    profile_id = create_uuid(email=instance.updated, updated_by=instance.upload_by_user, id=instance.version)
    profileId = model.objects.filter(profileId =profile_id)
    if profileId:
        if instance.upload_by.sub_user_type == 1:
            raise SuccessException({"message":"Uploaded Successfully"}, 200)
        else:
            raise ValidationError({"message": "You have already uploaded this profile"})
    instance.profileId = profile_id

# @receiver(post_save, sender = UserInformation)
# def onUpload(sender, created, instance, **kwargs):
#     data = TotalCalculation.objects.all().first()
#     data.total_resume += 1
#     data.save()

@receiver(post_delete, sender=UserInformation)
def post_save_image(sender, instance, *args, **kwargs):
    """ Clean Old Image file """
    try:
        instance.file.delete(save=False)
    except:
        pass


class Purchase(models.Model):
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    resume = models.ForeignKey(
        UserInformation,
        on_delete=models.SET_NULL,
        null=True,
        related_name='resume_purchased'
    )
    purchased_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True
    )
    purchased_at = models.DateTimeField(default=timezone.now)
    expired_at = models.DateTimeField(null=True)

    def __str__(self):
        resume_name = self.resume.full_name if self.resume and hasattr(self.resume, 'full_name') else "Unknown Resume"
        purchaser_name = self.purchased_by.get_full_name() if self.purchased_by else "Unknown User"
        return f"{resume_name} purchased by {purchaser_name} at {self.purchased_at} and will expire at {self.expired_at}"

    def save(self, *args, **kwargs):
        if not self.expired_at:
            self.expired_at = self.purchased_at + timezone.timedelta(days=7)
        return super().save(*args, **kwargs)


class ResumeRating(models.Model):
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='user_resume_rating')
    resume = models.ForeignKey(UserInformation, on_delete=models.SET_NULL, null=True, related_name='resume_ratings')
    rating = models.FloatField(default=0.0, null=True)
    description = models.TextField(blank=True)
    rated_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.user}"

    class Meta:
        verbose_name = "ResumeRating"
        verbose_name_plural = "ResumeRatings"


@receiver(post_save, sender=ResumeRating)
def update_resume_price(sender, instance, created, **kwargs):
    if created:
        wallet = instance.user.tat_wallet
        wallet.current_balance += settings.XTALENTRU_REVIEW_COIN
        wallet.save()
    if instance.resume.resume_ratings.count() > 100:
        avg_rating = instance.resume.resume_ratings.all().aggregate(Avg('rating'))
        profile_rating = round(avg_rating['rating__avg'] * 2) / 2
        uploader_rating = round(instance.resume.owned_by.rating * 2) / 2
        rating = round((profile_rating + uploader_rating) / 2)
        profile_rating = ProfileRatingAmount.objects.get(min_value__gt=rating, max_value__lte=rating)
        coins = profile_rating.cent * settings.XTALENTRU_PURCHASE_COIN
        instance.resume.resume_price = coins
        instance.resume.save()
        return instance
