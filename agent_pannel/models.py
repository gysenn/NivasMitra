from django.db import models
from django.contrib.auth.models import User


class Property(models.Model):

    FEATURE_REQUEST_STATUS = (
        ("none", "No Request"),
        ("pending", "Pending Review"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    )

    PROPERTY_TYPES = (
        ("House", "House"),
        ("Apartment", "Apartment"),
        ("Land", "Land"),
        ("Commercial", "Commercial"),
        ("Villa", "Villa"),
    )

    PURPOSE_CHOICES = (
        ("Sale", "Sale"),
        ("Rent", "Rent"),
    )

    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("available", "Available"),
        ("sold", "Sold"),
        ("rented", "Rented"),
        ("rejected", "Rejected"),
    )

    agent = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="properties"
    )

    title = models.CharField(max_length=200)
    property_code = models.CharField(max_length=30, unique=True, blank=True)
    property_type = models.CharField(max_length=50, choices=PROPERTY_TYPES)
    purpose = models.CharField(max_length=20, choices=PURPOSE_CHOICES, default="Sale")
    price = models.DecimalField(max_digits=14, decimal_places=2)
    location = models.CharField(max_length=150)
    address = models.CharField(max_length=255, blank=True)
    bedrooms = models.IntegerField(default=0)
    halls = models.IntegerField(default=0)
    kitchens = models.IntegerField(default=0)
    area = models.IntegerField(default=0)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    image = models.ImageField(upload_to="properties/", blank=True, null=True)
    is_featured = models.BooleanField(default=False)
    featured_request_status = models.CharField(max_length=20, choices=FEATURE_REQUEST_STATUS, default="none")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    view_count = models.PositiveIntegerField(default=0)

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new and not self.property_code:
            self.property_code = f"PR-{self.id:05d}"
            super().save(update_fields=["property_code"])

    def __str__(self):
        return f"{self.title} ({self.property_code})"

    @property
    def action_label(self):
        return "Rent" if self.purpose == "Rent" else "Buy"


class PropertyImage(models.Model):

    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name="gallery_images"
    )

    image = models.ImageField(upload_to="properties/gallery/")

    def __str__(self):
        return f"Image for {self.property.title}"

