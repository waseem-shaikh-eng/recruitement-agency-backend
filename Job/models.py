import uuid

import regex
from django.db import models

from genesisrecurit.helper import distance
from masterdata.models import *
from django.utils import timezone
from django.utils.text import slugify
from Authentication.models import *
from datetime import time, datetime
from django.db.models import Q
import re
from DocumentExtraction.models import *
import random


shiftDetail = (
    ('First Shift', 'First Shift'),
    ('Second Shift', 'Second Shift'),
    ('Night Shift', 'Night Shift'),
    ('Flexible Shift', 'Flexible Shift'),
)

job_status = (
    (1, 'Job Applied'),
    (2, 'Application viewed'),
    (3, 'Interview Schedule'),
    (4, 'Interview Complete'),
    (5, 'Shortlisted'),
    (6, 'Rejected'),
    (7, 'Offer Letter Provided'),
    (8, 'Offer Accepted'),
    (9, 'Archived')
)

job_post_status = ((1, 'Job Open'),
                   (2, 'Position Full filled'))


SECURITY_CLEARANCE = (
    ("CO", "Confidential"),
    ("SE", "Secret"),
    ("TS", "Top Secret SCI"),
    ("TB", "Top Secret SSBI"),
    ("NO", "None"),
)

JOB_TYPE = (
    ("FT", "Full time"),
    ("CN", "Contract"),
    ("CH", "Contract to hire"),
    ("TE", "Temporary"),
    ("FR", "Freshers"),
    ("IN", "Internship"),
    ("PT", "Part time"),
    ("RT", "Remote")
)

REMOTE = (
    ("HY", "Hybrid"),
    ("RT", "Remote"),
)

HIRING_FOR = (("S", "Self"), ("C", "Client"))


class BaseModel(models.Model):
    uid = models.UUIDField(default=uuid.uuid4, editable=False)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True, related_name="%(class)s_created_by")
    created_at = models.DateTimeField(default=timezone.now)
    updated_by = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True, related_name="%(class)s_updated_by")

    class Meta:
        abstract = True


class JobTemplate(BaseModel):
    job_title = models.CharField(max_length=100)
    description = models.TextField()
    keyword = models.TextField()

    def __str__(self):
        return self.job_title


class SMSTemplate(BaseModel):
    name = models.CharField(max_length=150)
    sms_body = models.CharField(max_length=189)

    def __str__(self):
        return f"{self.created_by}"


class SearchManager(models.QuerySet):
    def search(self, **kwargs):
        query = self.filter(is_active=True)
        search_query = re.split(r'[`!@#$%^&*()_+\-=\[\]{};\':"\\|,.<>\/?~]', kwargs.get('query'))
        location = re.split(r'[`!@#$%^&*()_+\-=\[\]{};\':"\\|,.<>\/?~]', kwargs['location'])
        q = Q()
        for key in search_query:
            if key != "":
                key = key.strip()
                q |= Q(company_name__display_name__icontains=key)
                q |= Q(job__description__icontains=key)
                q |= Q(job_name__icontains=key)
        query = query.filter(q)
        q = Q()
        for key in location:
            if key != "":
                q |= Q(company_name__city=key)
                q |= Q(company_name__state=key)
        query_data = query.filter(q)
        return query_data


class JobListing(BaseModel):
    job_listing_id = models.CharField(max_length=10, null=True, unique=True)
    slug = models.SlugField(max_length=250, blank=True)
    job_req = models.CharField(max_length=15, blank=True, null=True)
    job_name = models.CharField(max_length=255, blank=True)
    job_description = models.TextField(blank=True)
    location = models.CharField(max_length=255, blank=True, null=True)
    job_type = models.CharField(max_length=2, choices=JOB_TYPE, null=True)
    remote = models.CharField(max_length=2, choices=REMOTE, null=True)
    hiring_for = models.CharField(max_length=1, choices=HIRING_FOR, null=True)
    company_name = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True)
    description = models.TextField(blank=True)
    last_date_to_apply = models.DateTimeField(default=timezone.now)
    posted = models.DateTimeField(default=timezone.now)
    keyword = models.TextField(blank=True)
    job_post_status = models.IntegerField(default=1, choices=job_post_status)
    is_active = models.BooleanField(default=True)
    is_preferred = models.BooleanField(default=False)
    add_eeo = models.BooleanField(default=False)
    add_about_company = models.BooleanField(default=False)
    no_visa_candidate = models.BooleanField(default=False)
    add_security_clearance = models.CharField(max_length=11, null=True)
    objects = SearchManager.as_manager()

    def __str__(self):
        return str(self.job_name) + " -- " + str(self.company_name)

    def has_related_object(self):
        try:
            self.job_applied
        except JobApplied.DoesNotExist:
            pass
        return


@receiver(pre_save, sender=JobListing)
def createSlug(sender, instance, **kwargs):
    if not instance.slug:
        a = "self"
        strtime = "".join(str(datetime.now()).replace(":","-").replace(" ", "").replace(".", "").split("-"))
        string = f"{instance.job_name} {instance.company_name.display_name if instance.company_name else a} {strtime[-7:]}"
        instance.slug = slugify(string)

    if not instance.job_req:
        klass = instance.__class__
        is_flag = True
        while is_flag:
            number = random.randint(1000,9999)
            company_code = instance.created_by.company_code
            code = f"{company_code}{number}"
            if not klass.objects.filter(job_req=code).exists():
                is_flag = False
                instance.job_req = code





@receiver(pre_save, sender=JobListing)
def createTransactionId(sender, instance, **kwargs):
    if not instance.job_listing_id or len(instance.job_listing_id) < 1:
        klass = instance.__class__
        obj = klass.objects.filter(job_listing_id__contains="DT").last()
        if obj:
            trans_id = obj.job_listing_id
            tr = regex.sub("[A-Za-z]", "", trans_id)
            tr = int(tr) + 1
            new = f"DT{tr}"
            instance.job_listing_id = new
        else:
            instance.job_listing_id = "DT123456"



class JobApplied(BaseModel):
    job = models.ForeignKey(JobListing, on_delete=models.CASCADE, related_name="job_applied", null=True)
    applied_by = models.ForeignKey(User, on_delete=models.CASCADE, null=True, related_name='applied_by')
    resume = models.ForeignKey(UserInformation, on_delete=models.CASCADE, null=True, related_name="applied_resume")
    applied_on = models.DateTimeField(default=timezone.now)
    current_city = models.CharField(max_length=200, blank=True, help_text="Current City", verbose_name="Current City")
    current_state = models.CharField(max_length=200, blank=True, help_text="Current State", verbose_name="Current State")
    away_from_job_location = models.CharField(blank=True)
    status = models.IntegerField(default=1, choices=job_status)

    def __str__(self):
        return self.applied_by.full_name()


    def get_status(self):
        for choice in job_status:
            if choice[0] == self.status:
                return choice[1]

@receiver(pre_save, sender=JobApplied)
def update_location(sender, instance, **kwargs):
    current_city, current_state = instance.current_city, instance.current_state
    try:
        job_city, job_state = instance.job.location.split("-")
        try:
            loc1 = Zipcode.objects.filter(city=current_city.strip(), state=current_state.strip()).first()
            loc2 = Zipcode.objects.filter(city=job_city.strip(), state=job_state.strip()).first()
            if all([loc1, loc2]):
                instance.away_from_job_location = distance(loc1.lat, loc1.long, loc2.lat, loc2.long)
        except Zipcode.DoesNotExist:
            pass
    except ValueError:
        pass




class JobRating(BaseModel):
    job = models.OneToOneField(JobListing, on_delete=models.SET_NULL, null=True)
    rated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    rating_on = models.DateTimeField(default=timezone.now)
    rate = models.FloatField(default=5)
    feedback = models.TextField()

    def __int__(self):
        return self.job.company_name.id


DIFF = (
    ('B', "Beginner"),
    ('I', "Intermediate"),
    ('E', "Expert")
)

DURATION = (
    ('HR', 'Hourly Rate'),
    ('PB', 'Project Budget'),
)

STATUS = (
    ('Y', "Yet to Start"),
    ('O', "On Going"),
    ('C', "Completed")
)


class Project(BaseModel):
    slug = models.SlugField(max_length=250, blank=True)
    project_type = models.CharField(max_length=100)
    project_headline = models.CharField(max_length=255)
    project_title = models.CharField(max_length=255)
    project_description = models.TextField()
    budget_type = models.CharField(max_length=2, choices=DURATION)
    amount_from = models.FloatField(default=0.0)
    amount_to = models.FloatField(default=0.0)
    max_project_budget = models.FloatField(default=0.0)
    skill = models.TextField()
    how_long_it_take = models.CharField(max_length=100)
    experience_level = models.CharField(max_length=50)
    is_contract_to_hire = models.BooleanField(default=False)
    project_status = models.CharField(max_length=2, choices=STATUS, default='Y')
    is_remote = models.BooleanField(default=False)

    def __str__(self):
        return self.project_title

    def save(self, *arg, **kwargs):
        if not self.slug:
            strtime = "".join(str(time()).split("."))
            string = "%s-%s" % (strtime[7:], self.project_title)
            self.slug = slugify(string)
        return super(Project, self).save(*arg, **kwargs)


class ProjectApplied(BaseModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="project_applied", null=True)
    applied_by = models.ForeignKey(User, on_delete=models.CASCADE, null=True, related_name='project_applied_by')
    resume = models.ForeignKey(UserInformation, on_delete=models.CASCADE, null=True,
                               related_name="project_applied_resume")
    applied_on = models.DateTimeField(default=timezone.now)
    status = models.IntegerField(default=1, choices=job_status)

    def __str__(self):
        return self.applied_by.full_name()

    def __int__(self):
        return self.job.company_name.id

    def get_status(self):
        for choice in job_status:
            if choice[0] == self.status:
                return choice[1]


class SaveProjectByUser(BaseModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="project_save", null=True)
    saved_by = models.ForeignKey(User, on_delete=models.CASCADE, null=True, related_name='project_saved_by')

    def __str__(self):
        return f"{self.project.project_title} {self.saved_by.full_name}"


class ProjectMedia(BaseModel):
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    file = models.FileField('project_managent', blank=True, null=True)
    caption = models.CharField(max_length=255)


project_type = enumerate(['Gallery', 'Case Study', 'Classic'], start=1)


class ProjectManagement(BaseModel):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='user_project_management')
    title = models.CharField(max_length=255)
    media = models.ManyToManyField(ProjectMedia, related_name='project_media')
    hourly_rate = models.FloatField(default=0.0)
    skill = models.ManyToManyField('masterdata.Skill')
    role = models.CharField(max_length=255)
    completion_date = models.DateField()
    project_url = models.URLField(blank=True, null=True)
    project_task = models.TextField(blank=True)
    project_solution = models.TextField(blank=True)
    project_description = models.TextField(blank=True)
    is_complete = models.BooleanField(default=False)
    template_type = models.IntegerField(default=project_type)

    def template(self):
        return self.template_type

    def get_skill(self):
        return ",".join([x for x in self.skill.all()])


class PreferredSlot(BaseModel):
    slot_name = models.CharField(max_length=25)
    price = models.FloatField(default=0.0)
    description = models.TextField()
