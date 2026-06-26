from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class Parcel(models.Model):
    STATUS_CHOICES = [
        ('pending',    'Pending'),
        ('in_transit', 'In Transit'),
        ('delivered',  'Delivered'),
        ('failed',     'Delivery Failed'),
    ]
    recipient_phone = models.CharField(max_length=20, blank=True)
    tracking_number   = models.CharField(max_length=20, unique=True)
    sender_name       = models.CharField(max_length=100)
    recipient_name    = models.CharField(max_length=100)
    recipient_address = models.TextField()
    recipient_email   = models.EmailField(blank=True)
    recipient_phone   = models.CharField(max_length=20, blank=True)
    photo             = models.ImageField(upload_to='parcels/', blank=True, null=True)
    weight            = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True)
    length            = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True)
    width             = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True)
    height            = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True)
    status            = models.CharField(
                            max_length=20,
                            choices=STATUS_CHOICES,
                            default='pending'
                        )
    created_at        = models.DateTimeField(auto_now_add=True)
    updated_at        = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.tracking_number
    STATUS_CHOICES = [
        ('pending',    'Pending'),
        ('in_transit', 'In Transit'),
        ('delivered',  'Delivered'),
        ('failed',     'Delivery Failed'),
    ]
    weight    = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True, help_text='kg')
    length    = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True, help_text='cm')
    width     = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True, help_text='cm')
    height    = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True, help_text='cm')

    tracking_number   = models.CharField(max_length=20, unique=True)
    sender_name       = models.CharField(max_length=100)
    recipient_name    = models.CharField(max_length=100)
    recipient_address = models.TextField()
    recipient_email   = models.EmailField(blank=True)
    photo             = models.ImageField(upload_to='parcels/', blank=True, null=True)
    status            = models.CharField(
                            max_length=20,
                            choices=STATUS_CHOICES,
                            default='pending'
                        )
    created_at        = models.DateTimeField(auto_now_add=True)
    updated_at        = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.tracking_number

class ParcelHistory(models.Model):
    parcel     = models.ForeignKey(Parcel, on_delete=models.CASCADE, related_name='history')
    status     = models.CharField(max_length=20, choices=Parcel.STATUS_CHOICES)
    changed_at = models.DateTimeField(auto_now_add=True)
    note       = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f"{self.parcel.tracking_number} - {self.status}"

class Customer(models.Model):
    user             = models.OneToOneField(User, on_delete=models.CASCADE)
    phone            = models.CharField(max_length=20, blank=True)
    created_at       = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.username

class Profile(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('staff', 'Staff'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='staff')

    def __str__(self):
        return f"{self.user.username} ({self.role})"


@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_profile(sender, instance, **kwargs):
    # Create profile if it doesn't exist yet
    Profile.objects.get_or_create(user=instance)