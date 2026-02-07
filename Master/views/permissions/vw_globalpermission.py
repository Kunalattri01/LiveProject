from django.shortcuts import render, redirect
from django.views import View
from Database.models import *
from django.http import JsonResponse
from django.db.models import *

class GlobalPermissionView(View):
    def get(self , request):

        if call:= request.GET.get("call"):
            userid = request.GET.get("userid")
            permtype = request.GET.get("permtype")

            if call=="get_data":
                data = None
                if permtype == "Buyer":
                    final_data = list(Buyer_Mt.objects.filter(active = True).values("buyer_code","buyer_name"))
                    user_perm = GlobalPermissions.objects.filter(user_id = userid, perm_type = 'Buyer',deleted = False).values('buyer_code')
                   
                    for row in final_data:
                        row['perm_check'] = False
                        for val in user_perm:
                            if row['buyer_code'] == val['buyer_code']:
                                row['perm_check'] = True
                                
                elif permtype == "Unit":
                    final_data  = list(Unit.objects.values("unit_code","unit_name"))
                    user_perm = GlobalPermissions.objects.filter(user_id = userid , perm_type = "Unit" , deleted = False).values("unit_code")
                    
                    for row in final_data:
                        row['perm_check'] = False
                        for val in user_perm:
                            if row['unit_code'] == val['unit_code']:
                                row['perm_check'] = True
                                
                elif permtype == "Other":
                    
                    data = list(PermissionList.objects.filter(perm_type = 'Special').values("perm_code","perm_name","menu_code",menuname=F("menu_code__menu_name"),module=F("menu_code__parent__menu_name")))
                    user_perm = GlobalPermissions.objects.filter(user_id=userid,perm_type = "Other", deleted=False).values("perm_code")

                    for row in data:
                        row['perm_check'] = False
                        for val in user_perm:
                            if row['perm_code'] == val['perm_code']:
                                row['perm_check'] = True
                                
                    final_data = []
                    for row in data:
                        is_same = False
                        for val in final_data:
                            if row['module'] == val['module']:
                                val['dtls'].append({
                                    'perm_code': row['perm_code'], 
                                    'perm_name': row['perm_name'], 
                                    'menu_code': row['menu_code'], 
                                    'menuname': row['menuname'],
                                    'perm_check': row['perm_check']
                                })
                                is_same = True
                                
                        if not is_same:
                            final_data.append({
                                'module': row['module'],
                                'dtls' : [{
                                    'perm_code': row['perm_code'], 
                                    'perm_name': row['perm_name'], 
                                    'menu_code': row['menu_code'], 
                                    'menuname': row['menuname'],
                                    'perm_check': row['perm_check']
                                }]
                            })

            return JsonResponse(final_data,safe=False)

        employee_data = Employee.objects.filter(active=True).values("empcode","empname")
        buyer_data = Buyer_Mt.objects.values("buyer_code", "buyer_name")
        perm_code = PermissionList.objects.filter(perm_type = "special").values("perm_code", "perm_name")

        context = {
            "employee_data": employee_data,
            "buyer_data":buyer_data,
            "base_rights" : request.base_rights,
            "perm_code": perm_code,
            "show_input_block": True,
        }
        return render(request,"permissions/globalpermission.html", context)

    
    def post(self , request):
        
        user_id = request.POST.get("user_id")
        perm_type = request.POST.get("perm_type")

        if counter:= request.POST.get("counter"):
            counter = int(counter)+1

            for i in range(counter):
                perm_check = request.POST.get(f"perm_check[{i}]")
                
                if perm_type == 'Buyer':
                    buyer = request.POST.get(f"buyer[{i}]")
                    
                    if buyer and user_id:
                        data = {
                            "user_id" : Employee.objects.get(empcode = user_id),
                            "perm_type" : perm_type,
                            "buyer_code" : Buyer_Mt.objects.get(buyer_code = buyer),
                        }

                        if is_data:= GlobalPermissions.objects.filter(buyer_code = buyer , user_id = user_id):
                            if not perm_check:
                                is_data.update(deleted = True)
                            elif perm_check:
                                is_data.update(deleted = False)
                        else:
                            if perm_check: 
                                GlobalPermissions.objects.create(**data)

                elif perm_type == 'Unit':
                    unit = request.POST.get(f"unit[{i}]")
                    if unit and user_id:
                        data = {
                            "user_id": Employee.objects.get(empcode = user_id),
                            "perm_type": perm_type,
                            "unit_code": Unit.objects.get(unit_code = unit),
                        }
                        if is_data:= GlobalPermissions.objects.filter(user_id = user_id , unit_code = unit):
                            if not perm_check:
                                is_data.update(deleted = True)
                            elif perm_check:
                                is_data.update(deleted = False)
                        else:
                            if perm_check:
                                GlobalPermissions.objects.create(**data)
                                
                elif perm_type == 'Other':
                    special_count = int(request.POST.get(f'special_counter_{i}'))
                    
                    for j in range(special_count):
                    
                        menu = request.POST.get(f"menu_code_{i}_{j}")
                        perm_code = request.POST.get(f"perm_code_{i}_{j}")
                        perm_check = request.POST.get(f"perm_check_{i}_{j}")

                        if menu and perm_code and user_id:

                            data = {
                                "user_id": Employee.objects.get(empcode = user_id),
                                "menu_code": Menubar.objects.get(menu_code = menu),
                                "perm_code": PermissionList.objects.get(perm_code = perm_code),
                                "perm_type": perm_type,
                            }
                            if is_data:= GlobalPermissions.objects.filter(user_id = user_id , menu_code = menu , perm_code = perm_code):

                                if not perm_check:
                                    is_data.update(deleted = True)
                                if perm_check:
                                    is_data.update(deleted = False)
                            else:
                                if perm_check:
                                    GlobalPermissions.objects.create(**data)

        return redirect("GlobalPermissionPage")