from django.contrib import admin
from .models import Parcel, Profile

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role']

# Register your models here.
from .models import Parcel
@admin.register(Parcel)
class ParcelAdmin(admin.ModelAdmin):
    list_display = ('tracking_number', 'status')
    search_fields = ('tracking_number',)
    list_filter = ('status',)

