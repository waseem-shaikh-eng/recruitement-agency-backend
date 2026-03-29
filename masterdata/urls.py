from django.urls import path
from .views import *

urlpatterns = [
    path('blockkeyword', blockKeyword.as_view(), name="blockKeyword"),
    path('skillsets', SkillSet.as_view(), name="skills"),
    path('countryAndStateView', CountryAndStateView.as_view(), name="CountryAndStateView"),
    path('workAuthorization', WorkAuthorization.as_view(), name="WorkAuthorization"),
    path('workAuth', WorkAuthView.as_view(), name="WorkAuth"),
    path('cityname', CityName.as_view(), name="CityName"),
    path('zipcode', ZipcodeView.as_view(), name="Zipcode"),
    path('experience', ExperienceView.as_view(), name='ExperienceView'),
    path('preposition', PrepositionView.as_view(), name='PrepositionView'),
    path('city', City.as_view(), name='City'),
]
