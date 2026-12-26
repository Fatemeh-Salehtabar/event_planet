from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class EventUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Event Planet", {"fields": ("role",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Event Planet", {"fields": ("role",)}),)
