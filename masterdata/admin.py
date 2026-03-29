from django.contrib import admin
from .models import *


@admin.register(BlockDomain)
class BlockDomainAdmin(admin.ModelAdmin):
    list_display = ['domain', 'date']
    readonly_fields = ['date']

    def save_model(self, request, obj, form, change):
        obj.userwhoadded = request.user
        super().save_model(request, obj, form, change)


@admin.register(BlockKeyword)
class BlockkeywordAdmin(admin.ModelAdmin):
    list_display = ['keyword', ]


@admin.register(CountryAndState)
class CountryAndStateAdmin(admin.ModelAdmin):
    list_display = ['abbreviation', 'name', 'country']


@admin.register(Zipcode)
class ZipcodeAdmin(admin.ModelAdmin):
    list_display = ['zip', 'city', 'state', 'areacode', 'lat', 'long']


@admin.register(Streetab)
class StreetabAdmin(admin.ModelAdmin):
    list_display = ['streetab']


@admin.register(WorkAuthorizationStatus)
class workAuthorizationAdmin(admin.ModelAdmin):
    list_display = ['code', 'data']


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):
    list_display = ['keyword', ]


@admin.register(PrepositionBlock)
class PrepositionBlockAdmin(admin.ModelAdmin):
    list_display = ['prepositions']


@admin.register(skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ['name', 'parent', 'created_at']


@admin.register(Metro)
class MetroAdmin(admin.ModelAdmin):
    list_display = ['metro', 'zip']


admin.site.register(Industry)
admin.site.register(SkillMatch)
admin.site.register(Education)
admin.site.register(JobTitle)
admin.site.register(WorkSector)

@admin.register(IndustrySector)
class IndustrySectorAdmin(admin.ModelAdmin):
    list_display = ['name']
    ordering = ['name']
    search_fields = ['name']


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ['name']
    ordering = ['name']
    search_fields = ['name']


@admin.register(SkillType)
class SkillTypeAdmin(admin.ModelAdmin):
    list_display = ['types', 'skill']


@admin.register(CompanyDisplayName)
class CompanyDisplayNameAdmin(admin.ModelAdmin):
    list_display = ['name']


@admin.register(CoinsPerMillion)
class CoinsAdmin(admin.ModelAdmin):
    list_display = ['resume_permillion', 'cent', 'get_million']


@admin.register(ProfileRatingAmount)
class ProfileRatingAmountAdmin(admin.ModelAdmin):
    list_display = ['min_value', 'max_value', 'cent']


@admin.register(TransactionValue)
class TransactionValueAdmin(admin.ModelAdmin):
    list_display = ['min_value', 'max_value', 'cent']


@admin.register(KeywordExclusion)
class KeywordExclusionAdmin(admin.ModelAdmin):
    list_display = ['name']


@admin.register(EmailList)
class EmailListAdmin(admin.ModelAdmin):
    list_display = ["domain"]
