from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.contrib import messages

class MachineBrandView(View):
    def get(self,request):
        
        search_indices = list(range(2))
        
        machine_brand_code = request.GET.get('machine_brand_code')
        
        with connection.cursor() as cursor:
            
            fetch = """ select * from Machine_Brand """
            cursor.execute(fetch)
            data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            fetch_1 = """ select * from Machine_Brand where Mc_Brand_Code = %s """
            cursor.execute(fetch_1,(machine_brand_code,))
            selected_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
        
        context = {
            "base_rights" : request.base_rights,
            "show_input_block": True,
            'data': data,
            'selected_data': selected_data,
            'search_indices': search_indices,
        }
        
        return render(request,'machine_details/machine_brand.html',context)
    
    def post(self,request):
        
        machine_brand_code = request.POST.get('machine_brand_code')
        machine_brand = request.POST.get('machine_brand')
        active = request.POST.get('active')
        
        with connection.cursor() as cursor:
            
            if not machine_brand_code:
                
                check = """ select * from Machine_Brand where Brand_Name = %s  """
                cursor.execute(check,(machine_brand,))
                existing_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                if existing_data:
                    messages.warning(request,f'Data for the [{machine_brand}] already Exists')
                    
                else:
                    insert = """ INSERT INTO Machine_Brand (Mc_Brand_Code, Brand_Name, Active)
                                    SELECT ISNULL(MAX(Mc_Brand_Code), 0) + 1, %s, %s FROM Machine_Brand; """
                    cursor.execute(insert,(machine_brand, active))
                    
                    messages.success(request, 'Data Has Been Saved Successfully')  
            
            else:          
                
                check = """ select * from Machine_Brand where Brand_Name = %s and active = %s """
                cursor.execute(check,(machine_brand,active))
                is_noChange = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                if not is_noChange :
                
                    update = """ update Machine_Brand set Brand_Name = %s, Active = %s  where Mc_Brand_Code = %s """
                    cursor.execute(update,(machine_brand, active, machine_brand_code))
                
                    messages.warning(request,'Data Has Updated Successfully')
                    
                else:
                    messages.warning(request,f'Data for the [{machine_brand}] already Exists')
        
        return redirect('MachineBrandPage')