# apps/console/models.py

from django.db import models
from apps.users.models import User  # Your global User model

class SideMenuCategory(models.Model):
    STATUS_CHOICES = [
        ('AC', 'Active'),
        ('NA', 'Inactive'),
    ]

    smnu_cat_id = models.AutoField(primary_key=True)
    smnu_cat_code = models.CharField(max_length=30, unique=True, help_text="e.g., DASH, USER, SETT")
    smnu_cat_name = models.CharField(max_length=50, help_text="Display name in sidebar")
    smnu_cat_parent = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='subcategories')
    smnu_cat_status = models.CharField(max_length=2, choices=STATUS_CHOICES, default='AC')
    
    smnu_cat_actv_icon = models.CharField(max_length=50, blank=True, help_text="Icon class, e.g., 'fas fa-users'")
    smnu_cat_inct_icon = models.CharField(max_length=50, blank=True, help_text="Icon class, e.g., 'fas fa-users'")
    
    smnu_cat_order = models.PositiveIntegerField(default=0, help_text="Display order")

    class Meta:
        db_table = 'sidemenu_categories'          # New clean table name
        verbose_name = "Side Menu Category"
        verbose_name_plural = "Side Menu Categories"
        ordering = ['smnu_cat_order', 'smnu_cat_name']

    def __str__(self):
        return self.smnu_cat_name

class SideMenuItem(models.Model):
    STATUS_CHOICES = [
        ('AC', 'Active'),
        ('NA', 'Inactive'),
    ]

    smnu_item_id = models.AutoField(primary_key=True)
    smnu_item_code = models.CharField(max_length=50, unique=True, help_text="e.g., USER_LIST, PHOTO_UPLOAD")
    smnu_item_name = models.CharField(max_length=100, help_text="Menu link text")
    smnu_item_status = models.CharField(max_length=2, choices=STATUS_CHOICES, default='AC')
    smnu_item_cat = models.ForeignKey(SideMenuCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name='items')
    smnu_item_url = models.CharField(max_length=100, blank=True, null=True, help_text="Django URL name, e.g., 'user_list'")
    smnu_item_actv_icon = models.CharField(max_length=50, blank=True, help_text="Icon class, e.g., 'fas fa-users'")
    smnu_item_inct_icon = models.CharField(max_length=50, blank=True, help_text="Icon class, e.g., 'fas fa-users'")
    smnu_item_order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'sidemenu_items'               # New clean table name
        verbose_name = "Side Menu Item"
        verbose_name_plural = "Side Menu Items"
        ordering = ['smnu_item_order', 'smnu_item_name']

    def __str__(self):
        return self.smnu_item_name

class UserSideMenuPermission(models.Model):
    usmp_id = models.AutoField(primary_key=True)
    usmp_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sidemenu_permissions')
    usmp_item = models.ForeignKey(SideMenuItem, on_delete=models.CASCADE)

    class Meta:
        db_table = 'user_sidemenu_permissions'    # New clean table name
        unique_together = ('usmp_user', 'usmp_item')
        verbose_name = "User Side Menu Permission"
        verbose_name_plural = "User Side Menu Permissions"

    def __str__(self):
        return f"{self.usmp_user.email} → {self.usmp_item.smnu_item_name}"
    
    

# ===========================================TANENTSIDEMENUCATEGORY======================================