from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.contrib import messages

class MachineModelView(View):
    def get(self,request):
        
        search_indices = list(range(2))
        
        machine_model_code = request.GET.get('machine_model_code')
        
        with connection.cursor() as cursor:
            
            fetch = """ select * from Machine_Model """
            cursor.execute(fetch)
            data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            fetch_1 = """ select * from Machine_Model where Mc_Model_Code = %s """
            cursor.execute(fetch_1,(machine_model_code,))
            selected_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
        
        context = {
            "base_rights" : request.base_rights,
            "show_input_block": True,
            'data': data,
            'selected_data': selected_data,
            'search_indices': search_indices,
        }
        
        return render(request,'machine_details/machine_model.html',context)
    
    def post(self,request):
        
        machine_model_code = request.POST.get('machine_model_code')
        machine_model = request.POST.get('machine_model')
        active = request.POST.get('active')
        
        with connection.cursor() as cursor:
            
            if not machine_model_code:
                
                check = """ select * from Machine_Model where Model_Name = %s  """
                cursor.execute(check,(machine_model,))
                existing_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                if existing_data:
                    messages.warning(request,f'Data for the [{machine_model}] already Exists')
                    
                else:
                    insert = """ INSERT INTO Machine_Model (Mc_Model_Code, Model_Name, Active)
                                    SELECT ISNULL(MAX(Mc_Model_Code), 0) + 1, %s, %s FROM Machine_Model; """
                    cursor.execute(insert,(machine_model, active))
                    
                    messages.success(request, 'Data Has Been Saved Successfully')  
            
            else:          
                
                check = """ select * from Machine_Model where Model_Name = %s and active = %s """
                cursor.execute(check,(machine_model,active))
                is_noChange = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                if not is_noChange :
                
                    update = """ update Machine_Model set Model_Name = %s, Active = %s  where Mc_Model_Code = %s """
                    cursor.execute(update,(machine_model, active, machine_model_code))
                
                    messages.warning(request,'Data Has Updated Successfully')
                    
                else:
                    messages.warning(request,f'Data for the [{machine_model}] already Exists')
        
        
        return redirect('MachineModelPage')