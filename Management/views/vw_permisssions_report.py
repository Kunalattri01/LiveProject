from django.views import View
from django.shortcuts import render , redirect
from Database.models import Employee
from django.db import connection
from django.http import JsonResponse

class PermissionReportView(View):
    def get(self,request):
        
        user_dropdown = Employee.objects.filter(active = True).values('empcode','empname')
        user_id = request.GET.get('user')
        
        if user_id:
            query = """ EXEC GetUserPermissions @Used_Id = %s """
            with connection.cursor() as cursor:
                
                cursor.execute(query, [user_id])
                
                # Fetch column names (cursor.description)
                columns = [col[0] for col in cursor.description]
                
                permissions_data = cursor.fetchall()
                results = [dict(zip(columns, row)) for row in permissions_data]
                print(results)
        else:
            results = []
        
                
        # if call:= request.GET.get('call'):
        #     if call == 'get_data':
        #         user_id = request.GET.get('user')
        #         if user_id:
        #             query = """ EXEC GetUserPermissions @Used_Id = %s """
        #             with connection.cursor() as cursor:
                        
        #                 cursor.execute(query, [user_id])
                        
        #                 # Fetch column names (cursor.description)
        #                 columns = [col[0] for col in cursor.description]
                        
        #                 permissions_data = cursor.fetchall()
        #                 results = [dict(zip(columns, row)) for row in permissions_data]
        #                 return JsonResponse(results,safe=False)
        search_indices = list(range(7))
        context = {
            "main_buttons":True, 
            'base_rights': request.base_rights,
            "user_dropdown": user_dropdown,  
            "results":results,
            'search_indices':search_indices,
        }
        return render(request,'permissions_report.html',context)
    
    def post(self,request):            
                
        return redirect('PermissionReportPage')