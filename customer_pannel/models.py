from django.db import models
from django.contrib.auth.models import User
from agent_pannel.models import Property


class Inquiry(models.Model):

    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("replied", "Replied"),
        ("closed", "Closed"),
    )

    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name="inquiries"
    )

    customer = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="customer_inquiries"
    )

    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    reply_message = models.TextField(blank=True, null=True)
    replied_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="inquiry_replies")
    replied_at = models.DateTimeField(null=True, blank=True)
    customer_reply = models.TextField(blank=True, null=True)
    customer_replied_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Inquiry from {self.name} for {self.property.title}"


class Favorite(models.Model):

    customer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="favorites"
    )

    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name="favorited_by"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["customer", "property"], name="unique_customer_favorite")
        ]

    def __str__(self):
        return f"{self.customer.username} favorited {self.property.title}"

class Payment(models.Model):

    PAYMENT_METHODS = (
        ("esewa", "eSewa"),
        ("khalti", "Khalti"),
    )

    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("success", "Success"),
        ("failed", "Failed"),
    )

    customer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="customer_payments"
    )

    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name="property_payments"
    )

    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2
    )




    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHODS
    )

    transaction_uuid = models.CharField(
        max_length=150,
        unique=True,
        blank=True,
        null=True
    )

    transaction_code = models.CharField(
        max_length=150,
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.customer.username} - {self.property.title} - {self.payment_method}"