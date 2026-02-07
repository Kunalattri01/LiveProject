from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.contrib import messages

class RequirementTypeView(View):
    def get(self,request):
        
        search_indices = list(range(2))
        
        req_type_code = request.GET.get('req_type_code')
        
        with connection.cursor() as cursor:
            
            fetch = """ select * from Requirement_Type """
            cursor.execute(fetch)
            data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            fetch_1 = """ select * from Requirement_Type where Req_Type_Code = %s """
            cursor.execute(fetch_1,(req_type_code,))
            selected_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
        
        context = {
            "base_rights" : request.base_rights,
            "show_input_block": True,
            'data': data,
            'selected_data': selected_data,
            'search_indices': search_indices,
        }
        
        return render(request , 'machine_details/requirement_type.html',context)
    
    def post(self,request):
        
        requirement_type_code = request.POST.get('requirement_type_code')
        requirement_type = request.POST.get('req_type')
        active = request.POST.get('active')
        
        with connection.cursor() as cursor:
            
            if not requirement_type_code:
                
                check = """ select * from Requirement_Type where Req_Name = %s  """
                cursor.execute(check,(requirement_type,))
                existing_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                if existing_data:
                    messages.warning(request,f'Data for the [{requirement_type}] already Exists')
                    
                else:
                    insert = """ INSERT INTO Requirement_Type (Req_Type_Code, Req_Name, Active)
                                    SELECT ISNULL(MAX(Req_Type_Code), 0) + 1, %s, %s FROM Requirement_Type """
                    cursor.execute(insert,(requirement_type, active))
                    
                    messages.success(request, 'Data Has Been Saved Successfully')  
            
            else:          
                
                check = """ select * from Requirement_Type where Req_Name = %s and active = %s """
                cursor.execute(check,(requirement_type,active))
                is_noChange = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                if not is_noChange :
                
                    update = """ update Requirement_Type set Req_Name = %s, Active = %s  where Req_Type_Code = %s """
                    cursor.execute(update,(requirement_type, active, requirement_type_code))
                
                    messages.warning(request,'Data Has Updated Successfully')
                    
                else:
                    messages.warning(request,f'Data for the [{requirement_type}] already Exists')
        
        return redirect('RequirementTypePage')