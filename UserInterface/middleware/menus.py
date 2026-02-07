from django.db import connections
from django.template.response import TemplateResponse
from Database.models import *
from django.db.models import F

class MenuMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Process request
        response = self.get_response(request)

        # Process response if it's a TemplateResponse
        if isinstance(response, TemplateResponse) and hasattr(request, 'menu_items'):
            response.context_data['menu_items'] = request.menu_items
        return response
    
    def process_view(self, request, view_func, view_args, view_kwargs):      
        data = self.build_menu_recursive()
        permissions_data = []
        if 'userid' in request.session:
            permissions_data = self.get_base_permissions(request.session['userid']) or []

        for row in permissions_data:
            for item in data:
                for item1 in item['main_menus']:
                    if row['Page'] == item1['menu_code']:
                        item['active'] = item1['active'] = True
                    if 'menu' in item1.keys():
                        for item2 in item1['menu']:
                            if row['Page'] == item2['menu_code']:
                                item['active'] = item1['active'] = item2['active'] = True
                            if 'submenu' in item2.keys():
                                for item3 in item2['submenu']:
                                    if row['Page'] == item3['menu_code']:
                                        item['active'] = item1['active'] = item2['active'] = item3['active'] = True

        request.menu_items = data

    def get_base_permissions(self,user_id):
        return list(UserPermissions.objects.filter(
            user_id=user_id, deleted=False,perm_type = 'Base', perm_code__perm_name  = 'R'
        ).values(Page=F('menu_code')).distinct())

    def build_menu_recursive(self):
        data = Menubar.objects.filter(has_parent=False).order_by('position').values('id', 'menu_name','menu_code', 'url', 'position','active')
        for row in data:
            row['active'] = False
            menu_list = Menubar.objects.filter(parent=row['id']).order_by('position').values('id', 'menu_name','menu_code', 'url', 'has_child', 'position','active')
            row['main_menus'] = menu_list
            for item in menu_list:
                item['active'] = False
                if item['has_child']:
                    submenu = Menubar.objects.filter(parent=item['id']).order_by('position').values('id', 'menu_name','menu_code', 'url', 'has_child', 'position','active')
                    item['menu'] = submenu
                    for val in submenu:
                        val['active'] = False
                        if val['has_child']:
                            submenu1 = Menubar.objects.filter(parent=val['id']).order_by('position').values('id', 'menu_name','menu_code', 'url', 'has_child', 'position','active')
                            val['submenu'] = submenu1
                            for row in submenu1:
                                row['active'] = False
        return data



