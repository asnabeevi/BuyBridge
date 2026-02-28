from django.db import models
from django.conf import settings

# Create your models here.
class VendorProfile(models.Model):
    """Vendor profile linked to a user account."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    business_name = models.CharField(max_length=255)
    address = models.TextField()
    approved = models.BooleanField(default=False)

    def __str__(self):
        return self.business_name
