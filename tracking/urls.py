from django.urls import include, path  # type: ignore
from . import views
from django.conf.urls.i18n import i18n_patterns
import django.conf.urls.i18n as i18n

urlpatterns = [
     path('i18n/', include('django.conf.urls.i18n')),
    path('',                            views.search,         name='search'),
    path('dashboard/',                  views.dashboard,      name='dashboard'),
    path('parcels/',                    views.parcel_list,    name='parcel_list'),
    path('parcels/add/',                views.parcel_add,     name='parcel_add'),
    path('parcels/<int:pk>/edit/',      views.parcel_edit,    name='parcel_edit'),
    path('parcels/<int:pk>/delete/',    views.parcel_delete,  name='parcel_delete'),
    path('parcels/<int:pk>/print/',     views.parcel_print,   name='parcel_print'),
    path('register/',           views.customer_register,   name='customer_register'),
    path('my-parcels/',         views.customer_dashboard,  name='customer_dashboard'),
    # REST API
    path('api/parcels/',                       views.api_parcel_list, name='api_parcel_list'),
    path('api/track/<str:tracking_number>/',   views.api_track,       name='api_track'),

    path('parcels/<int:pk>/qr/', views.parcel_qr, name='parcel_qr'),
    path('reports/monthly/', views.monthly_report, name='monthly_report'),
    # Export
    path('export/csv/',                     views.export_csv,     name='export_csv'),
    path('export/pdf/',                     views.monthly_report, name='monthly_report'),
]