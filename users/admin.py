from django.contrib import admin

from .models import PasswordResetOTP, User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("id", "username", "email", "role", "phone", "is_staff")
    search_fields = ("username", "email", "phone")


@admin.register(PasswordResetOTP)
class PasswordResetOTPAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "phone", "is_used", "created_at")
    list_filter = ("is_used", "created_at")
    search_fields = ("user__username", "phone", "code")
