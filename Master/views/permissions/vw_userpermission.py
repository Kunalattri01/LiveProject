from django.shortcuts import render, redirect
from django.views import View
from Database.models import *
from django.db.models import F
from django.http import JsonResponse

class UserPermissionView(View):
    def get(self,request):
        if call := request.GET.get("call"):

            user_id = request.GET.get("userid")
            module = request.GET.get("module")
            # module = "MU0004"
            if call=="get_data":
                menu_data = Menubar.objects.filter(has_child=False, has_parent= True , url__isnull=False, parent__menu_code=module,permission_list__perm_type="Base").values(
                    'menu_code','menu_name',
                    permcode = F("permission_list__perm_code"),permname = F("permission_list__perm_name"),
                    parent_menucode = F("parent__menu_code"),parent_menuname=F("parent__menu_name"))

                perm_data = UserPermissions.objects.filter(menu_code__parent__menu_code = module, user_id = user_id, deleted = False).values('menu_code','perm_code')

                for row in menu_data:
                    row['IsPerm'] = False
                    for val in perm_data:
                        if row['menu_code'] == val['menu_code'] and row['permcode'] == val['perm_code']:
                            row['IsPerm'] = True
                        
                new_data = []

                for row in menu_data:
                    is_exits = False
                    for val in new_data:
                        if row['menu_code'] == val['menu_code']:
                            val['permission'].append({
                                                'perm_code' : row['permcode'],
                                                'perm_name' : row['permname'],
                                                'IsPerm' : row['IsPerm'],
                                            })
                            is_exits = True
                

                    if not is_exits:
                        new_data.append({'menu_code' : row['menu_code'], 'menu_name' : row['menu_name'], 'parent_menucode' :  row['parent_menucode'], 'parent_menuname' : row['parent_menuname'], 
                                            'permission' : [{
                                                'perm_code' : row['permcode'],
                                                'perm_name' : row['permname'],
                                                'IsPerm' : row['IsPerm'],
                                            }]
                                        })    
                
                return JsonResponse(new_data, safe = False)
            else:
                return JsonResponse([], safe = False)



        employee_data = Employee.objects.filter(active=True).values("empcode","empname")
        # module = Menubar.objects.filter(has_child=False, has_parent= True , url__isnull=False).values(menucode = F("parent__menu_code"),menuname=F("parent__menu_name")).distinct()
        
        module = Menubar.objects.filter(has_child=False, has_parent= True , url__isnull=False).values("parent__menu_code","parent__menu_name","parent__parent__menu_name").distinct()

        context = {
            "base_rights": request.base_rights,
            "employee_data": employee_data,
            "module": module,
            "show_input_block": True,
        }
        return render(request,"permissions/userpermission.html",context)

    def post(self,request):
        
        if counter := request.POST.get('counter'):
            counter = int(counter) + 1
            user_id = request.POST.get("emp_code")
            for i in range(counter):
                parent_menucode = request.POST.get(f'parent_menucode[{i}]')
                menu_code = request.POST.get(f'menu_code[{i}]')
                for x in range(5):
                    perm = request.POST.get(f'perm[{i}][{x}]')
                    perm_check = request.POST.get(f'perm_check[{i}][{x}]')
                    if is_data := UserPermissions.objects.filter(menu_code = menu_code , perm_code = perm , user_id = user_id):
                            if perm_check: 
                                is_data.update(deleted = False)
                            else:
                                is_data.update(deleted = True)
                    else:
                        if perm_check:
                            data = {
                                "user_id" : Employee.objects.get(empcode=user_id),
                                "menu_code" : Menubar.objects.get(menu_code=menu_code),
                                "perm_type" : 'Base',
                                "perm_code" : PermissionList.objects.get(perm_code = perm),
                                "created_by" : Employee.objects.get(empcode=request.session['userid'])
                            }
                            
                            UserPermissions.objects.create(**data)
        return redirect("UserPermissionPage")
