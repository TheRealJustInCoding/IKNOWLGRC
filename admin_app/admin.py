from django.contrib import admin
from django.contrib import admin
from .models import Admin, Staff, Event
# Register your models here.

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "type", "venue", "start", "end", "is_public")
    list_filter = ("type", "is_public")
    search_fields = ("title", "venue")

admin.site.register(Admin)
admin.site.register(Staff)
