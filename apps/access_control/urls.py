from django.urls import path
from apps.access_control import views

urlpatterns = [
    path("roles/", views.roles_list, name="access-roles-list"),
    path("roles/<int:pk>/", views.role_detail, name="access-role-detail"),
    path("elements/", views.elements_list, name="access-elements-list"),
    path("elements/<int:pk>/", views.element_detail, name="access-element-detail"),
    path("rules/", views.rules_list, name="access-rules-list"),
    path("rules/<int:pk>/", views.rule_detail, name="access-rule-detail"),
    path("user-roles/", views.user_roles_list, name="access-user-roles-list"),
    path("user-roles/<int:pk>/", views.user_role_detail, name="access-user-role-detail"),
]
