from django.db import models
from apps.users.models import User  # Global shared User model

class TenantSideMenuCategory(models.Model):
    STATUS_CHOICES = [
        ('AC', 'Active'),
        ('NA', 'Inactive'),
    ]

    cat_id = models.AutoField(primary_key=True)
    cat_code = models.CharField(max_length=30, unique=True, help_text="e.g., DASH, USER, SETT")
    cat_name = models.CharField(max_length=50, help_text="Display name in sidebar")
    cat_parent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='subcategories'
    )
    cat_status = models.CharField(max_length=2, choices=STATUS_CHOICES, default='AC')
    cat_actv_icon = models.CharField(max_length=50, blank=True, help_text="Active icon class, e.g., 'fas fa-home'")
    cat_inct_icon = models.CharField(max_length=50, blank=True, help_text="Inactive icon class")
    cat_order = models.PositiveIntegerField(default=0, help_text="Display order")

    class Meta:
        db_table = 'tenant_sidemenu_categories'
        verbose_name = "Tenant Side Menu Category"
        verbose_name_plural = "Tenant Side Menu Categories"
        ordering = ['cat_order', 'cat_name']

    def __str__(self):
        return self.cat_name

class TenantSideMenuItem(models.Model):
    STATUS_CHOICES = [
        ('AC', 'Active'),
        ('NA', 'Inactive'),
    ]

    item_id = models.AutoField(primary_key=True)
    item_code = models.CharField(max_length=50, unique=True, help_text="e.g., TENANT_DASHBOARD, PHOTO_LIST")
    item_name = models.CharField(max_length=100, help_text="Menu link text")
    item_status = models.CharField(max_length=2, choices=STATUS_CHOICES, default='AC')
    item_category = models.ForeignKey(
        TenantSideMenuCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='items'
    )
    item_url_name = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Django URL name in tenant URLs, e.g., 'tenant_dashboard_home'"
    )
    item_actv_icon = models.CharField(max_length=50, blank=True)
    item_inct_icon = models.CharField(max_length=50, blank=True)
    item_order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'tenant_sidemenu_items'
        verbose_name = "Tenant Side Menu Item"
        verbose_name_plural = "Tenant Side Menu Items"
        ordering = ['item_order', 'item_name']

    def __str__(self):
        return self.item_name

class TenantUserSideMenuPermission(models.Model):
    perm_id = models.AutoField(primary_key=True)
    perm_user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='tenant_sidemenu_permissions'
    )
    perm_item = models.ForeignKey(
        TenantSideMenuItem,
        on_delete=models.CASCADE,
        related_name='user_permissions'
    )

    class Meta:
        db_table = 'tenant_user_sidemenu_permissions'
        unique_together = ('perm_user', 'perm_item')
        verbose_name = "Tenant User Side Menu Permission"
        verbose_name_plural = "Tenant User Side Menu Permissions"

    def __str__(self):
        return f"{self.perm_user.email} → {self.perm_item.item_name}"