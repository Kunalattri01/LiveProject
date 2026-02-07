from django.views import View
from django.shortcuts import render, redirect
from django.db import connection, connections
import pandas as pd
from django.http import JsonResponse
from Database.models import *
from UserInterface.middleware.menus import MenuMiddleware
from datetime import datetime, date

class RightsImportView(View):
    def get(self, request):
        
        import_from = request.GET.get('import_from')
        transfer_to = request.GET.get('transfer_to')
        
        data = MenuMiddleware.build_menu_recursive(self)
        
        permission = UserPermissions.objects.filter(
                    user_id= import_from, deleted=False, perm_type = 'Base', perm_code__perm_name  = 'R'
                ).values().distinct()
        
        print('data : ', data)
        print('permission : ', permission)
        
        # for row in data:
        #     for val in permission:
        #         if row['menu_code'] != val['menu_code']
        
        with connection.cursor() as cursor:
            sql_report = f""" Select M.Position, M.Parent, M1.MenuCode as Parent_MenuCode, M1.MenuName AS Parent_Menu, M.MenuCode, M.MenuName, U.Used_Id
                                    ,P.Perm_Type, P.Perm_Code, M.HasParent, M.HasChild,
									CASE 
										WHEN P.Perm_Name = 'R' Then 'READ'
										WHEN P.Perm_Name = 'W' Then 'WRITE'
										WHEN P.Perm_Name = 'M' Then 'MODIFY'
										WHEN P.Perm_Name = 'D' Then 'DELETE'
										ELSE UPPER(P.Perm_Type) END AS Perm_Name
									
                                    from Menubar M
                                        LEFT JOIN Menubar M1 ON M.Parent = M1.Id
                                        left JOIN PermissionList P ON M.MenuCode = P.Menu_Code AND P.Active = 1 AND P.Deleted = 0 AND P.Perm_Type = 'Base'
                                        left JOIN UserPermissions U ON P.Menu_Code = U.Menu_Code AND P.Perm_Code = U.Perm_Code AND P.Perm_Type = U.Perm_Type AND U.Deleted = 0
                                    where 
                                        (U.Used_Id = '{import_from}' or U.Used_Id is null) AND M.Active = 1
                                    Order by 
                                        M.Position ASC """

                                        
            cursor.execute(sql_report)
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
        result = []
        
        for row in report_data:
            is_exists = False

            for val in result:
                if row['MenuCode'] == val['MenuCode']:
                    val.get('Permissions').append({
                        'Perm_Name': row['Perm_Name'],
                        'Perm_Code': row['Perm_Code'],
                    })
                    is_exists = True
                    break

            if not is_exists:
                menu_entry = {
                    'Position': row['Position'],
                    'Parent': row['Parent'],
                    'Parent_MenuCode': row['Parent_MenuCode'],
                    'Parent_Menu': row['Parent_Menu'],
                    'MenuCode': row['MenuCode'],
                    'MenuName': row['MenuName'],
                    'Used_Id': row['Used_Id'],
                    'Perm_Type': row['Perm_Type'],
                    'HasParent': row['HasParent'],
                    'HasChild': row['HasChild'],
                }

                if row['Perm_Name'] is not None:
                    menu_entry['Permissions'] = [{
                        'Perm_Name': row['Perm_Name'],
                        'Perm_Code': row['Perm_Code'],
                    }]
                else:
                    menu_entry['Permissions'] = []

                result.append(menu_entry)



        for row in result:
            
            for val in data:
                if row['MenuCode'] == val['menu_code']:
                    val['Permissions'] = row['Permissions']
                    
                for item in val['main_menus']:
                    if row['MenuCode'] == item['menu_code']:
                        item['Permissions'] = row['Permissions']
                        
                    menu = item.get('menu')
                        
                    if menu:
                        for i in item.get('menu'):
                            if row['MenuCode'] == i['menu_code']:
                                i['Permissions'] = row['Permissions']
                                
                            submenu = i.get('submenu')
                        
                            if submenu:
                                for j in submenu:
                                    if row['MenuCode'] == j['menu_code']:
                                        j['Permissions'] = row['Permissions']

        dropdown_emp = Employee.objects.filter().values("empcode","empname")
        
        context = {
            "base_rights": request.base_rights,
            # 'main_buttons': True,
            'first_report' : True,
            'second_report' : True,
            'third_report' : True,
            'dropdown_emp' : dropdown_emp,
            'formatted_result' : data,
            'show_input_block' : True,
        }
                
        return render(request, 'rights_import.html', context)
        
    def post(self, request):
        
        view = request.GET.get('view') or 'BuyerWise'
        transfer_to = request.POST.get('transfer_to')
        
        entry_on = date.today()
        entry_by = request.session.get('userid')
        
        # if view == 'BuyerWise':
        #     view = 'Base'
            
        # elif view == 'UnitWise':
        #     view = 'Special'
        
        row_count = request.POST.get('row_count')
        
        # ------------------- Main Menus [ row_count ] ---------------------
        for i in range(int(row_count)):
            is_main_checked = request.POST.get(f'main_menu_checked_{i+1}')
            
            if is_main_checked:
                parent_count = request.POST.get(f'parent_count_{i+1}')
                
                # ---------------- parents ----------------------------
                for j in range(int(parent_count)):
                    
                    parent_Screen = request.POST.get(f'parent_{i+1}_{j+1}') # menu_code
                    notscreen = request.POST.get(f'notscreen_{i+1}_{j+1}')
                    
                    # ------------------- if Screen with R, W, M, D like rights ----------------------
                    if parent_Screen and not notscreen:
                        right_check = 4
                        
                        for k in range(int(right_check)):
                            
                            parent_right = 0 if request.POST.get(f'parent_right_{i+1}_{j+1}_{k+1}') else 1
                            parent_id = request.POST.get(f'parent_id_{i+1}_{j+1}_{k+1}') # perm_code
                                
                            if parent_id:
                                # print('parent_Screen : ', parent_Screen)
                                # print('parent_id : ', parent_id)
                                # print('transfer_to : ', transfer_to)
                                existing_permission = UserPermissions.objects.filter(menu_code = parent_Screen, perm_code = parent_id, perm_type = 'Base', user_id = transfer_to).values()
                                # print('existing_permission : ', existing_permission)
                                if existing_permission.exists():
                                    
                                    existing_permission.update(deleted = parent_right)
                                    print('updated', parent_Screen)
                                elif parent_right == 0:
                                    print('created')
                                    UserPermissions.objects.create(menu_code = Menubar.objects.get(menu_code = parent_Screen), 
                                                                    perm_code = PermissionList.objects.get(perm_code = parent_id), 
                                                                    perm_type = 'Base', 
                                                                    user_id = Employee.objects.get(empcode = transfer_to), 
                                                                    created_at = entry_on, 
                                                                    created_by = Employee.objects.get(empcode = entry_by), 
                                                                    deleted = parent_right)
                                
                                
                                
                                    print('parent_Screen : ',parent_Screen)
                                    print('parent_right : ',parent_right)
                                    print('parent_id : ', parent_id)
                            
                            
                    # # ------------------- Child Inside the Parent ---------------------
                    elif parent_Screen and notscreen:
                        
                        child_count = request.POST.get(f'child_{i+1}_{j+1}')
                        sub_menu_checked = request.POST.get(f'sub_menu_checked_{i+1}_{j+1}')
                        
                        if sub_menu_checked:
                            
                            for k in range(int(child_count)):
                                
                                child_Screen = request.POST.get(f'child_{i+1}_{j+1}_{k+1}')
                                notscreen = request.POST.get(f'notscreen_{i+1}_{j+1}_{k+1}')

                                # print('child_Screen : ', child_Screen)
                                # print('notscreen : ', notscreen)
                                
                                # ---------------------- [ if a submenu has the Screens ] ---------------------------
                                
                                if child_Screen and not notscreen:
                                    # print('namaste ji')
                                    right_check = 4
                                    
                                    for l in range(int(right_check)):
                                        
                                        child_right = 0 if request.POST.get(f'child_right_{i+1}_{j+1}_{k+1}_{l+1}') else 1
                                        child_id = request.POST.get(f'child_id_{i+1}_{j+1}_{k+1}_{l+1}')
                                        
                                        if child_id:

                                            existing_permission = UserPermissions.objects.filter(menu_code = child_Screen, perm_code = child_id, perm_type = 'Base', user_id = transfer_to).values()
                                            # print('existing_permission : ', existing_permission)
                                            if existing_permission.exists():
                                                
                                                existing_permission.update(deleted = child_right)
                                                print('updated', parent_Screen)
                                            elif child_right == 0:
                                                print('created')
                                                UserPermissions.objects.create(menu_code = Menubar.objects.get(menu_code = child_Screen), 
                                                                                perm_code = PermissionList.objects.get(perm_code = child_id), 
                                                                                perm_type = 'Base', 
                                                                                user_id = Employee.objects.get(empcode = transfer_to), 
                                                                                created_at = entry_on, 
                                                                                created_by = Employee.objects.get(empcode = entry_by), 
                                                                                deleted = child_right)
                                            
                                            print('child_Screen : ', child_Screen)
                                            print('child_right : ', child_right)
                                            print('child_id : ', child_id)
                                            
                                            
                    #           # ---------------------------- [ if a submenu has another submenu that is going to include the screen ] -------------
                                elif child_Screen and notscreen:
                                    print('elif')
                                    inner_sub_menu = request.POST.get(f'inner_sub_menu_{i+1}_{j+1}_{k+1}')
                                    
                                    if inner_sub_menu:
                                        subchild_count = request.POST.get(f'subchild_count_{i+1}_{j+1}_{k+1}')
                                        
                                        if subchild_count:
                                            
                                            for l in range(int(subchild_count)):
                                                
                                                subchild_Screen = request.POST.get(f'subchild_{i+1}_{j+1}_{k+1}_{l+1}')
                                                notscreen = request.POST.get(f'notscreen_{i+1}_{j+1}_{k+1}_{l+1}')
                                                
                                                
                                                if subchild_Screen and not notscreen:
                                                    
                                                    right_check = 4
                                    
                                                    for m in range(int(right_check)):
                                                        
                                                        subchild_right = 0 if request.POST.get(f'subchild_right_{i+1}_{j+1}_{k+1}_{l+1}_{m+1}') else 1
                                                        subchild_id = request.POST.get(f'subchild_id_{i+1}_{j+1}_{k+1}_{l+1}_{m+1}')
                                                        
                                                        if subchild_id:
                                            
                                                            # print('parent_Screen : ', parent_Screen)
                                                            # print('parent_id : ', parent_id)
                                                            # print('transfer_to : ', transfer_to)
                                                            existing_permission = UserPermissions.objects.filter(menu_code = subchild_Screen, perm_code = subchild_id, perm_type = 'Base', user_id = transfer_to).values()
                                                            # print('existing_permission : ', existing_permission)
                                                            if existing_permission.exists():
                                                                
                                                                existing_permission.update(deleted = subchild_right)
                                                                print('updated', parent_Screen)
                                                            elif subchild_right == 0:
                                                                print('created')
                                                                UserPermissions.objects.create(menu_code = Menubar.objects.get(menu_code = subchild_Screen), 
                                                                                                perm_code = PermissionList.objects.get(perm_code = subchild_id), 
                                                                                                perm_type = 'Base', 
                                                                                                user_id = Employee.objects.get(empcode = transfer_to), 
                                                                                                created_at = entry_on, 
                                                                                                created_by = Employee.objects.get(empcode = entry_by), 
                                                                                                deleted = subchild_right)
                                                            
                                                            
                                                            
                                                                # print('parent_Screen : ',parent_Screen)
                                                                # print('parent_right : ',parent_right)
                                                                # print('parent_id : ', parent_id)
                                                        
                                    # print(inner_sub_menu)
        return redirect('RightsImportPage')