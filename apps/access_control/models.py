from django.db import models
from apps.users.models import User


class Role(models.Model):
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "roles"

    def __str__(self) -> str:
        return self.name


class UserRole(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_roles")
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="user_roles")
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "user_roles"
        unique_together = ("user", "role")

    def __str__(self) -> str:
        return f"{self.user.email} → {self.role.name}"


class BusinessElement(models.Model):
    """
    Represents an application resource to which access rules can be applied.
    Examples: users, products, stores, orders, access_rules.
    """
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, default="")

    class Meta:
        db_table = "business_elements"

    def __str__(self) -> str:
        return self.name


class AccessRoleRule(models.Model):
    """
    Defines what a given role can do with a given business element.

    Permission semantics:
      read           — can read own objects
      read_all       — can read all objects (regardless of owner)
      create         — can create new objects
      update         — can update own objects
      update_all     — can update any object
      delete         — can delete own objects
      delete_all     — can delete any object
    """
    role = models.ForeignKey(
        Role, on_delete=models.CASCADE, related_name="access_rules"
    )
    element = models.ForeignKey(
        BusinessElement, on_delete=models.CASCADE, related_name="access_rules"
    )
    read_permission = models.BooleanField(default=False)
    read_all_permission = models.BooleanField(default=False)
    create_permission = models.BooleanField(default=False)
    update_permission = models.BooleanField(default=False)
    update_all_permission = models.BooleanField(default=False)
    delete_permission = models.BooleanField(default=False)
    delete_all_permission = models.BooleanField(default=False)

    class Meta:
        db_table = "access_roles_rules"
        unique_together = ("role", "element")

    def __str__(self) -> str:
        return f"{self.role.name} → {self.element.name}"


class TokenBlacklist(models.Model):
    """Stores revoked JWT tokens (used on logout and account deletion)."""
    token = models.TextField(unique=True)
    blacklisted_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    class Meta:
        db_table = "token_blacklist"

    def __str__(self) -> str:
        return f"Blacklisted at {self.blacklisted_at}"
