from django.contrib.auth.models import User
from django.db import models


class UserProfile(models.Model):

    ACCOUNT_TYPES = (
        ("admin", "Admin"),
        ("customer", "Customer"),
        ("agent", "Agent"),
    )

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile"
    )

    account_type = models.CharField(
        max_length=20,
        choices=ACCOUNT_TYPES
    )

    phone_number = models.CharField(
        max_length=20,
        blank=True,
        null=True
    )

    profile_picture = models.ImageField(
        upload_to="profile_pictures/",
        blank=True,
        null=True
    )

    preferred_location = models.CharField(max_length=150, blank=True)
    preferred_property_type = models.CharField(max_length=50, blank=True)
    preferred_purpose = models.CharField(max_length=20, blank=True)
    preferred_max_price = models.DecimalField(
        max_digits=14, decimal_places=2, blank=True, null=True
    )
    preferred_bedrooms = models.PositiveIntegerField(blank=True, null=True)

    def __str__(self):
        return self.user.username