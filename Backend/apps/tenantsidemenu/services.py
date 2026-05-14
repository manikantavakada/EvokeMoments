# apps/tenantsidemenu/services.py
from public.constants import DEFAULT_TANENT_MENU
from apps.tenantsidemenu.models import (  # ← Correct import path
    TenantSideMenuCategory,
    TenantSideMenuItem,
    TenantUserSideMenuPermission
)


# OLD LOGIC — preserved exactly, only field names fixed
class SideMenuService:
    @staticmethod
    def get_current_menu(request):
      
        if not request.user.is_authenticated:
            return {'menuList': [], 'hasPermissionForCurrPage': False}

        user = request.user

        # Copy the default menu (don't modify original)
        menu_list = [item.copy() for item in DEFAULT_TANENT_MENU]

        # Get allowed codes from DB (permissions) — FIXED field names
        allowed_codes = set(
            TenantUserSideMenuPermission.objects.filter(perm_user=user)  # ← perm_user
            .values_list('perm_item__item_code', flat=True)            # ← perm_item__item_code
        )

        url_lastpath = request.path.strip('/').split('/')[-1] or 'dashboard'
        has_curr_page = False
        has_permission_for_curr_page = True

        # Filter menu based on permissions (your old logic, unchanged)
        for obj in menu_list:
            if obj.get('subMenu'):
                # Submenu items
                for sub in obj['subMenu']:
                    if url_lastpath == sub['link']:
                        has_curr_page = True
                    if sub['code'] not in allowed_codes:
                        sub['code'] = None  # Mark for removal
                        if url_lastpath == sub['link']:
                            has_permission_for_curr_page = False

                # Remove denied sub-items
                obj['subMenu'] = [s for s in obj['subMenu'] if s.get('code') is not None]

                # Hide category if no sub-items left
                if not obj['subMenu']:
                    obj['code'] = None
            else:
                # Direct item
                if url_lastpath == obj['link']:
                    has_curr_page = True
                if obj['code'] not in allowed_codes:
                    obj['code'] = None
                    if url_lastpath == obj['link']:
                        has_permission_for_curr_page = False

        # Remove empty/hidden top-level items
        menu_list = [obj for obj in menu_list if obj.get('code') is not None]

        if not has_curr_page:
            has_permission_for_curr_page = False

        return {
            'menuList': menu_list,
            'hasPermissionForCurrPage': has_permission_for_curr_page
        }