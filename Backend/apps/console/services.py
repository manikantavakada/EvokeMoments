# apps/console/services.py
from public.constants import DEFAULT_ADMIN_MENU
from django.db.models import Prefetch
from .models import SideMenuCategory, SideMenuItem, UserSideMenuPermission

# OLD LOGIC
class SideMenuService:
    @staticmethod
    def get_current_menu(request):
       
        if not request.user.is_authenticated:
            return {'menuList': [], 'hasPermissionForCurrPage': False}

        user = request.user

        # Copy the default menu (don't modify original)
        menu_list = [item.copy() for item in DEFAULT_ADMIN_MENU]

        # Get allowed codes from DB (permissions)
        allowed_codes = set(
            UserSideMenuPermission.objects.filter(usmp_user=user)
            .values_list('usmp_item__smnu_item_code', flat=True)
        )

        url_lastpath = request.path.strip('/').split('/')[-1] or 'dashboard'
        has_curr_page = False
        has_permission_for_curr_page = True

        # Filter menu based on permissions (your old logic, improved)
        for obj in menu_list:
            if obj.get('subMenu'):
                filtered_subs = []

                for sub in obj['subMenu']:
                    if url_lastpath == sub['link']:
                        has_curr_page = True

                    if sub['code'] in allowed_codes:
                        filtered_subs.append(sub)
                    else:
                        if url_lastpath == sub['link']:
                            has_permission_for_curr_page = False

                obj['subMenu'] = filtered_subs

                # ✅ keep category if ANY sub-menu allowed
                if not obj['subMenu']:
                    obj['code'] = None

            else:
                # direct menu like Dashboard
                if url_lastpath == obj['link']:
                    has_curr_page = True

                if obj['code'] not in allowed_codes:
                    if url_lastpath == obj['link']:
                        has_permission_for_curr_page = False
                    obj['code'] = None
        # for obj in menu_list:
        #     if obj.get('subMenu'):
        #         # Submenu items
        #         for sub in obj['subMenu']:
        #             if url_lastpath == sub['link']:
        #                 has_curr_page = True
        #             if sub['code'] not in allowed_codes:
        #                 sub['code'] = None  # Mark for removal
        #                 if url_lastpath == sub['link']:
        #                     has_permission_for_curr_page = False

        #         # Remove denied sub-items
        #         obj['subMenu'] = [s for s in obj['subMenu'] if s.get('code') is not None]

        #         # Hide category if no sub-items left
        #         if not obj['subMenu']:
        #             obj['code'] = None
        #     else:
        #         # Direct item
        #         if url_lastpath == obj['link']:
        #             has_curr_page = True
        #         if obj['code'] not in allowed_codes:
        #             obj['code'] = None
        #             if url_lastpath == obj['link']:
        #                 has_permission_for_curr_page = False

        # Remove empty/hidden top-level items
        menu_list = [obj for obj in menu_list if obj.get('code') is not None]

        if not has_curr_page:
            has_permission_for_curr_page = False

        return {
            'menuList': menu_list,
            'hasPermissionForCurrPage': has_permission_for_curr_page
        }


