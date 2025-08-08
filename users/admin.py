from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Role

class CustomUserAdmin(UserAdmin):
    """
    Customizes the admin interface for the CustomUser model.
    """
    model = CustomUser
    # Add custom fields to the user display in the admin panel
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'get_roles')
    # Add custom fields to the fieldsets for editing a user
    fieldsets = UserAdmin.fieldsets + (
        (None, {'fields': ('phone_number', 'address', 'profile_picture', 'roles')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (None, {'fields': ('phone_number', 'address', 'profile_picture', 'roles')}),
    )

    def get_roles(self, obj):
        return ", ".join([role.name for role in obj.roles.all()])
    get_roles.short_description = 'Roles'

admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(Role)
