from django.contrib.auth.models import AbstractUser
from django.db import models

# Create your models here.
class User(AbstractUser):
    """Custom user with role and phone for vendor/customer flows."""
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('vendor', 'Vendor'),
        ('customer', 'Customer'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    phone = models.CharField(max_length=15, blank=True)


class PasswordResetOTP(models.Model):
    """Hashed OTP record for phone-based password reset."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="password_resets")
    phone = models.CharField(max_length=15)
    code_hash = models.CharField(max_length=128)
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"OTP for {self.user.username}"
