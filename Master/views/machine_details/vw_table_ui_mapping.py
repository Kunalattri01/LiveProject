from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.contrib import messages
from django.http import JsonResponse

class TableUIMappingView(View):
    def get(self,request):
        
        user_id = request.session.get('userid')
        
        with connection.cursor() as cursor:
            sql = """ select MenuCode, MenuName from Menubar where HasParent = 1 and HasChild = 0 and Active = 1 """
            cursor.execute(sql)
            dropdown_menu = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            sql_1 = """ select R.Req_Type_Code, R.Req_Name from GlobalPermissions G
                        join PermissionList P on G.Menu_Code = P.Menu_Code and P.Perm_Code = G.Perm_Code
                        join Requirement_Type R on P.Perm_Name = R.Req_Name
                        where G.Deleted = 0 and  P.Deleted = 0 and P.Active = 1 and G.User_Id = %s """
            cursor.execute(sql_1,(user_id,))
            dropdown_req_type = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            if call:= request.GET.get('call'):
                if call == 'get_data':
                    menu_code = request.GET.get('menu_code')
                    config_context = request.GET.get('config_context')
                    
                    if menu_code and config_context:
                        
                        fetch = """ select * from Dynamic_Table_Mt where MenuCode = %s and Mapped_For = %s order by Seq_No """
                        cursor.execute(fetch,(menu_code, config_context))
                        saved_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

                        if saved_data:

                            context = { 'status': 'already_saved', 'saved_data': saved_data }
                            
                            return JsonResponse(context,safe=False)
                            
                        else:

                            context = { 'row_count' : 0, 'status': 'fresh_entry' }
                            
                            return JsonResponse(context ,safe=False)
                    
            cursor.close()
        
        context = {
            "base_rights" : request.base_rights,
            "show_input_block": True,
            "dropdown_menu": dropdown_menu,
            "dropdown_req_type": dropdown_req_type,
            # 'data': data,
            # 'selected_data': selected_data,
            # 'search_indices': search_indices,
        }

        return render(request,'machine_details/table_ui_mapping.html',context)
    
    def post(self,request):
    
        menu_code = request.POST.get('menu_code')
        config_context = request.POST.get('config_context')
        row_count = int(request.POST.get('row_count'))
        
        is_saved = False
        is_updated = False
        
        with connection.cursor() as cursor:
        
            for i in range(row_count+1):
                               
                id = request.POST.get(f'id_{i}')
                seq_no = request.POST.get(f'seq_no_{i}')
                header_name = request.POST.get(f'header_name_{i}')
                field_type = request.POST.get(f'field_type_{i}')
                field_value = ''
                is_mandatory = 1 if request.POST.get(f'is_mandatory_{i}') else 0
                active = 1 if request.POST.get(f'active_{i}') else 0
                
                if seq_no and header_name and field_type:
                    
                    check = """ select * from Dynamic_Table_Mt where MenuCode = %s and Mapped_For = %s and Id = %s """
                    cursor.execute(check,(menu_code, config_context, id))
                    is_exists = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    print('is_exists',is_exists)
                    
                    if is_exists:
                        
                        update = """ update Dynamic_Table_Mt set Seq_No = %s , Header_Name = %s, Field_Type = %s, Field_Value = %s , Is_Mandatory = %s, 
                                        Active = %s where  MenuCode = %s and Mapped_For = %s and Id = %s  """
                                        
                        cursor.execute(update,( seq_no, header_name, field_type, field_value, is_mandatory, active, menu_code, config_context, id))
                        
                        is_updated = True
                        
                    else:
                    
                        insert = """ insert into Dynamic_Table_Mt(MenuCode, Mapped_For, Seq_No, Header_Name, Field_Type, Field_Value, Is_Mandatory, Active) 
                                        values(%s, %s, %s, %s, %s, %s, %s, %s) """
                        
                        cursor.execute(insert,(menu_code, config_context, seq_no, header_name, field_type, field_value, is_mandatory, active ))
                        
                        is_saved = True
                    
            cursor.close()
            
        if is_saved:
            messages.success(request,'Data has been saved Successfully')
        elif is_updated:
            messages.warning(request,'Data has been updated Successfully')

        return redirect('TableUIMappingPage')