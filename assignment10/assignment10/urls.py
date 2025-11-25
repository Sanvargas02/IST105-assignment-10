from django.contrib import admin
from django.urls import path
from geoapp import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.continent_form, name='continent_form'),
    path('search/', views.search_results, name='search_results'),
    path('history/', views.history, name='history'),
]