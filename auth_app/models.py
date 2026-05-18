from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils import timezone
import secrets
from django.utils.translation import gettext_lazy as _
from enum import Enum


class UserManager(BaseUserManager):
    def create_user(self, email, password=None):
        if not email:
            raise ValueError('Users must have an email address')
        user = self.model(email=self.normalize_email(email))
        user.set_password(password)
        user.save(using=self._db)
        return user
    
class User(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        ADMIN = 'admin', _('Admin')
        STAFF = 'staff', _('Staff')
        PARTNER = 'partner', _('Partner')
        STAKEHOLDER = 'stakeholder', _('Stakeholder')
        USER = 'user', _('User')
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=128)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.USER,
    )
    is_online = models.BooleanField(default=0)  # Required for login
    is_archived = models.BooleanField(default=0)
    is_verified = models.BooleanField(default=0)
    is_staff = models.BooleanField(default=0)  # Required for admin
    date_joined = models.DateTimeField(default=timezone.now)
    verification_token = models.CharField(max_length=100, blank=True, null=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    class Meta:
        db_table = 'user_account'  # Ensure this matches your database table

    def __str__(self):
        return self.email

    def is_admin(self):
        return self.role == self.Role.ADMIN

    def is_role_staff(self):
        return self.role == self.Role.STAFF
    
    def is_partner(self):
        return self.role == self.Role.PARTNER

    def is_stakeholder(self):
        return self.role == self.Role.STAKEHOLDER
    
    def is_user(self):
        return self.role == self.Role.USER


class TokenURL(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    token = models.CharField(max_length=32, unique=True, default=secrets.token_hex(16))

    def regenerate_token(self):
        """Generate a new token"""
        self.token = secrets.token_hex(16)
        self.save()

    class Meta:
        db_table = 'token_urls'  # Ensure this matches your database table

class FailedLoginAttempt(models.Model):
    email = models.EmailField(unique=True)
    failed_attempts = models.IntegerField(default=0)
    last_failed_attempt = models.DateTimeField(auto_now=True)
    lock_until = models.DateTimeField(null=True, blank=True)  # Timestamp to lock the account

    class Meta:
        db_table = 'login_attempt'  # Ensure this matches your database table

    def __str__(self):
        return self.email

    def can_attempt_login(self):
        # If the user has failed 3 times, check if 3 minutes have passed
        if self.failed_attempts >= 3:
            if timezone.now() < self.lock_until:
                return False  # Lock user out if they haven't waited enough time
        return True