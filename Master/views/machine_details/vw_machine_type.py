from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.contrib import messages

class MachineTypeView(View):
    def get(self,request):
        
        search_indices = list(range(3))
        
        machine_type_code = request.GET.get('machine_type_code')
        
        with connection.cursor() as cursor:
            
            fetch = """ select * from Machine_Type -- Order By CASE WHEN PREFIX_CODE IS NOT NULL THEN 0 ELSE 1 END """
            cursor.execute(fetch)
            data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            fetch_1 = """ select * from Machine_Type where Mc_Type_Code = %s """
            cursor.execute(fetch_1,(machine_type_code,))
            selected_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
        
        
        context = {
            "base_rights" : request.base_rights,
            "show_input_block": True,
            'data': data,
            'selected_data': selected_data,
            'search_indices': search_indices,
        }
        
        return render(request,'machine_details/machine_type.html',context)
    
    def post(self,request):
        
        machine_type_code = request.POST.get('machine_type_code')
        machine_type = request.POST.get('machine_type')
        prefix_code = request.POST.get('prefix_code')
        active = request.POST.get('active')
        
        with connection.cursor() as cursor:
            
            if not machine_type_code:
                
                check = """ select * from Machine_Type where Machine_Type = %s  """
                cursor.execute(check,(machine_type,))
                existing_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                if existing_data:
                    messages.warning(request,f'Data for the [{machine_type}] already Exists')
                    
                else:
                    insert = """
                        INSERT INTO Machine_Type (Mc_Type_Code, Machine_Type, Prefix_Code, Active)
                        SELECT ISNULL(MAX(Mc_Type_Code), 0) + 1, %s, %s, %s FROM Machine_Type;
                    """
                    cursor.execute(insert, (machine_type, prefix_code, active))
                    
                    messages.success(request, 'Data Has Been Saved Successfully')  
            
            else:          
                
                check = """ select * from Machine_Type where Machine_Type = %s and active = %s and Prefix_Code = %s """
                cursor.execute(check,(machine_type, active, prefix_code))
                is_noChange = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                if not is_noChange :
                
                    update = """ update Machine_Type set Machine_Type = %s, Active = %s , Prefix_Code = %s where Mc_Type_Code = %s """
                    cursor.execute(update,(machine_type, active, prefix_code, machine_type_code))
                
                    messages.warning(request,'Data Has Updated Successfully')
                    
                else:
                    messages.warning(request,f'Data for the [{machine_type}] already Exists')
                
        
        return redirect('MachineTypePage')