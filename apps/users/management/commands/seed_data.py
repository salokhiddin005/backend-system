"""
Usage:
    python manage.py seed_data
    python manage.py seed_data --flush   # wipe existing data first
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.users.models import User
from apps.access_control.models import (
    Role,
    UserRole,
    BusinessElement,
    AccessRoleRule,
)

ROLES = [
    {"name": "admin",   "description": "Full system access. Can manage all resources and access rules."},
    {"name": "manager", "description": "Can manage products and stores, view all orders and users."},
    {"name": "user",    "description": "Can manage own products, stores, and orders."},
    {"name": "guest",   "description": "Read-only access to products and stores."},
]

ELEMENTS = [
    {"name": "users",        "description": "User accounts"},
    {"name": "products",     "description": "Product catalog"},
    {"name": "stores",       "description": "Store listings"},
    {"name": "orders",       "description": "Customer orders"},
    {"name": "access_rules", "description": "Access control rules and role assignments"},
]

# (role, element, read, read_all, create, update, update_all, delete, delete_all)
RULES = [
    # ── admin: unrestricted ──────────────────────────────────────────────────
    ("admin", "users",        True,  True,  True,  True,  True,  True,  True),
    ("admin", "products",     True,  True,  True,  True,  True,  True,  True),
    ("admin", "stores",       True,  True,  True,  True,  True,  True,  True),
    ("admin", "orders",       True,  True,  True,  True,  True,  True,  True),
    ("admin", "access_rules", True,  True,  True,  True,  True,  True,  True),
    # ── manager: broad access, no destructive deletes ────────────────────────
    ("manager", "users",        True,  True,  False, False, False, False, False),
    ("manager", "products",     True,  True,  True,  True,  True,  True,  False),
    ("manager", "stores",       True,  True,  True,  True,  True,  True,  False),
    ("manager", "orders",       True,  True,  False, True,  True,  False, False),
    ("manager", "access_rules", False, False, False, False, False, False, False),
    # ── user: own resources only ─────────────────────────────────────────────
    ("user", "users",        True,  False, False, True,  False, False, False),
    ("user", "products",     True,  False, True,  True,  False, True,  False),
    ("user", "stores",       True,  False, True,  True,  False, True,  False),
    ("user", "orders",       True,  False, True,  True,  False, True,  False),
    ("user", "access_rules", False, False, False, False, False, False, False),
    # ── guest: read-only on public resources ─────────────────────────────────
    ("guest", "users",        False, False, False, False, False, False, False),
    ("guest", "products",     True,  True,  False, False, False, False, False),
    ("guest", "stores",       True,  True,  False, False, False, False, False),
    ("guest", "orders",       False, False, False, False, False, False, False),
    ("guest", "access_rules", False, False, False, False, False, False, False),
]

TEST_USERS = [
    {
        "first_name": "Admin", "last_name": "Superuser", "patronymic": "Adminovich",
        "email": "admin@example.com", "password": "Admin1234!", "role": "admin",
    },
    {
        "first_name": "Maria", "last_name": "Manager", "patronymic": "Managerovna",
        "email": "manager@example.com", "password": "Manager1234!", "role": "manager",
    },
    {
        "first_name": "John", "last_name": "Doe", "patronymic": "Johnovich",
        "email": "user@example.com", "password": "User1234!", "role": "user",
    },
    {
        "first_name": "Guest", "last_name": "Visitor", "patronymic": "",
        "email": "guest@example.com", "password": "Guest1234!", "role": "guest",
    },
]


class Command(BaseCommand):
    help = "Seed the database with roles, business elements, access rules, and test users."

    def add_arguments(self, parser):
        parser.add_argument(
            "--flush",
            action="store_true",
            help="Delete all existing seed data before inserting.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["flush"]:
            self.stdout.write("Flushing existing data...")
            AccessRoleRule.objects.all().delete()
            UserRole.objects.all().delete()
            BusinessElement.objects.all().delete()
            Role.objects.all().delete()
            User.objects.all().delete()

        self.stdout.write("Creating roles...")
        role_map = {}
        for data in ROLES:
            role, created = Role.objects.get_or_create(
                name=data["name"], defaults={"description": data["description"]}
            )
            role_map[role.name] = role
            status = "created" if created else "already exists"
            self.stdout.write(f"  Role '{role.name}': {status}")

        self.stdout.write("Creating business elements...")
        element_map = {}
        for data in ELEMENTS:
            element, created = BusinessElement.objects.get_or_create(
                name=data["name"], defaults={"description": data["description"]}
            )
            element_map[element.name] = element
            status = "created" if created else "already exists"
            self.stdout.write(f"  Element '{element.name}': {status}")

        self.stdout.write("Creating access rules...")
        for (role_name, elem_name, read, read_all, create, update, update_all, delete, delete_all) in RULES:
            rule, created = AccessRoleRule.objects.update_or_create(
                role=role_map[role_name],
                element=element_map[elem_name],
                defaults={
                    "read_permission": read,
                    "read_all_permission": read_all,
                    "create_permission": create,
                    "update_permission": update,
                    "update_all_permission": update_all,
                    "delete_permission": delete,
                    "delete_all_permission": delete_all,
                },
            )
            status = "created" if created else "updated"
            self.stdout.write(f"  Rule [{role_name} → {elem_name}]: {status}")

        self.stdout.write("Creating test users...")
        for data in TEST_USERS:
            if User.objects.filter(email=data["email"]).exists():
                self.stdout.write(f"  User '{data['email']}': already exists, skipping")
                continue
            user = User(
                first_name=data["first_name"],
                last_name=data["last_name"],
                patronymic=data["patronymic"],
                email=data["email"],
            )
            user.set_password(data["password"])
            user.save()
            UserRole.objects.create(user=user, role=role_map[data["role"]])
            self.stdout.write(f"  User '{data['email']}' ({data['role']}): created")

        self.stdout.write(self.style.SUCCESS("\nSeed data loaded successfully."))
        self.stdout.write("\nTest credentials:")
        for u in TEST_USERS:
            self.stdout.write(f"  [{u['role']:8s}]  {u['email']}  /  {u['password']}")
