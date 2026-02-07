from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.contrib import messages

class MachinePartsView(View):
    def get(self,request):
        
        search_indices = list(range(3))
        
        machine_parts_code = request.GET.get('machine_parts_code')
        
        with connection.cursor() as cursor:
            
            dropdown = """ select Mc_Type_Code , Machine_Type from Machine_Type where Active = 1 order by Machine_Type """
            cursor.execute(dropdown)
            dropdown_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            fetch = """ select P.Id, P.Mc_Parts_Code, P.Parts_Name, P.Mc_Type_Code, T.Machine_Type, P.Active 
                            from Machine_Parts P
                            join Machine_Type T on P.Mc_Type_Code = T.Mc_Type_Code  """
                            
            cursor.execute(fetch)
            data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
            fetch_1 = """ select * from Machine_Parts where Mc_Parts_Code = %s """
            cursor.execute(fetch_1,(machine_parts_code,))
            selected_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
        
        context = {
            "base_rights" : request.base_rights,
            "show_input_block": True,
            "dropdown_data": dropdown_data,
            'data': data,
            'selected_data': selected_data,
            'search_indices': search_indices,
        }
        
        return render(request,'machine_details/machine_parts.html',context)
    
    def post(self,request):
        
        machine_parts_code = request.POST.get('machine_parts_code')
        machine_type = request.POST.get('machine_type')
        machine_part = request.POST.get('machine_part')
        active = request.POST.get('active')
        
        with connection.cursor() as cursor:
            
            if not machine_parts_code:
                
                check = """ select * from Machine_Parts where Parts_Name = %s and Mc_Type_Code = %s  """
                cursor.execute(check,(machine_part, machine_type))
                existing_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                if existing_data:
                    messages.warning(request,'Selected Pair already Exists')
                    
                else:
                    insert = """ INSERT INTO Machine_Parts (Mc_Parts_Code, Mc_Type_Code, Parts_Name, Active)
                                    SELECT ISNULL(MAX(Mc_Parts_Code), 0) + 1, %s, %s, %s FROM Machine_Parts; """
                    cursor.execute(insert,(machine_type ,machine_part, active))
                    
                    messages.success(request, 'Data Has Been Saved Successfully')  
            
            else:          
                
                check = """ select * from Machine_Parts where Parts_Name = %s and Mc_Type_Code = %s """
                cursor.execute(check,(machine_part, machine_type))
                is_noChange = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                if not is_noChange :
                
                    update = """ update Machine_Parts set Mc_Type_Code = %s, Parts_Name = %s, Active = %s  where Mc_Parts_Code = %s """
                    cursor.execute(update,(machine_type, machine_part, active, machine_parts_code))
                
                    messages.warning(request,'Data Has Updated Successfully')
                    
                else:
                    messages.warning(request,f'Data for the [{machine_type}] already Exists')
        
        return redirect('MachinePartsPage')