from django.views import View
from django.shortcuts import redirect,render
from django.http import JsonResponse
from Database.models import *
from django.db.models import *

class PermissionListView(View): 
    def get(self , request):
        # base_rights = ['R','W','M']
        # if 'R' not in base_rights:
        #     return redirect("DashboardPage")

        permission_given = PermissionList.objects.filter(active = True).values("active","perm_type","perm_code","perm_name","menu_code",parentname = F("menu_code__parent__menu_name"),menuname = F("menu_code__menu_name"))
        new_data = []
        for row in permission_given:
            is_exists = False
            for val in new_data:
                if (row['parentname'] == val['parentname'] and row['menuname'] == val['menuname']  and row['perm_type'] == val['perm_type']):
                    is_exists = True
                    
                    val['permission'].append({
                                                'perm_code' : row['perm_code'],
                                                'perm_name' : row['perm_name'],
                                            })
            
            if not is_exists:
    
                new_data.append({'parentname': row['parentname'], 'menuname': row['menuname'], 'menu_code' :  row['menu_code'], 'perm_type': row['perm_type'] , 'active': row['active']
                                    ,'permission': [{'perm_code': row['perm_code'],'perm_name':row['perm_name']},]
                                })


        menu_data = Menubar.objects.filter(has_child=False, has_parent= True , url__isnull=False).values("menu_code", "menu_name")

        selected_data = PermissionList.objects.filter(menu_code = request.GET.get('menu_code'), perm_type= request.GET.get('type')).values("active","menu_code","perm_type","perm_code",'perm_name')
        # print(selected_data)
        
        context = {
            "base_rights" : request.base_rights,
            "menu_data": menu_data,
            "show_input_block": True,
            "new_data":new_data,
            "selected_data": selected_data,
        }
        return render(request, "permissions/permissionlist.html",context)

    def post(self,request):

        menu_code = request.POST.get("menu_code")
        perm_type = request.POST.get("perm_type") 
        base_perm = request.POST.getlist("base_perm_name") or None
        spcl_perm = request.POST.getlist("spcl_perm_name")
        active = request.POST.get("active")

        if perm_type == "Base":
            perm_name = base_perm
        else:
            perm_name = spcl_perm
        
        for row in perm_name:
            last_code = PermissionList.objects.values("code_id").last()
            code_id = int(last_code['code_id'])+1 if last_code else 1
            perm_code = f"Perm{code_id:04d}"
            
            is_data = PermissionList.objects.filter(menu_code = menu_code, perm_name = row, perm_type = perm_type)
            data = {
                "menu_code": Menubar.objects.get(menu_code = menu_code),
                # "perm_code": perm_code,
                "perm_type": perm_type,
                "perm_name": row,
                "active": active,
            }
            if not is_data.exists():
                PermissionList.objects.create(code_id=code_id,perm_code=perm_code,**data)

                    # yeh ase update nhi hoga isska kuch sochna pdega tu ghr fir dekhte h okay ab kya karu ek kaam kr function bna le tb base rights vala
        return redirect("PermisssionListPage")