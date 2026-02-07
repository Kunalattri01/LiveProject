from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.http import JsonResponse
from django.contrib import messages
from Database.models import *
from django.db.models import F

class BidMgtMailView(View):
    def get(self,request):
        
        Mt_Id = request.GET.get('Mt_Id')
        
        dropdown_user = Employee.objects.filter(active = True, emp_dept__dept_name = 'DIRECTOR').values('empcode', 'empname')
        dropdown_menu = Menubar.objects.filter(has_child=False, has_parent= True , url__isnull=False).values(menucode = F("parent__menu_code"),menuname=F("parent__menu_name")).distinct()
        
        with connection.cursor() as cursor:
            
            # -------------------------- [ Selected data for Updation ] -------------------------------
            sql_selected = """ Select * from MANAGEMENT_MAIL_MT Where Id = %s """
            cursor.execute(sql_selected, (Mt_Id, ))
            selected_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
            # -------------------------- [ full table_record ] -------------------------------
            sql_fetch = """ Select * from MANAGEMENT_MAIL_MT """
            cursor.execute(sql_fetch)
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
        
        
        
        search_indices = list(range(5))
        
        context = {
            'base_rights': request.base_rights,
            'show_input_block': True,
            'dropdown_user': dropdown_user,
            'search_indices': search_indices,
            'report_data': report_data,
            'selected_data': selected_data,
            'dropdown_menu': dropdown_menu,
        }
        
        return render(request,'bid_management_mail.html',context)
    
    def post(self,request):
        
        mt_id = request.POST.get('mt_id')
        menu_code = request.POST.get('menu_code')
        emp_name = request.POST.get('emp_name')
        mail_to = request.POST.get('mail_to')
        active = request.POST.get('active')
        
        menu_name = Menubar.objects.filter(menu_code = menu_code).values('menu_name').first()
        menu_name = menu_name['menu_name'] if menu_name else None
        
        with connection.cursor() as cursor:
            
            if not mt_id:
                
                sql_insert = """ insert into MANAGEMENT_MAIL_MT(MENU_CODE, MENU_NAME, NAME, EMAIL, ACTIVE) values( %s, %s, %s, %s, %s )  """
                cursor.execute(sql_insert, (menu_code, menu_name, emp_name, mail_to, active, mt_id))
                messages.success(request, 'Data Has been Created Sucessfully')
                
            else:
                
                sql_update = """ UPDATE MANAGEMENT_MAIL_MT SET MENU_CODE = %s, MENU_NAME = %s, NAME = %s, EMAIL = %s, ACTIVE = %s WHERE ID = %s """    
                cursor.execute(sql_update, (menu_code, menu_name, emp_name, mail_to, active, mt_id))
                messages.success(request, 'Data Has been Updated Sucessfully')
        
        return redirect('BidMgtMailPage')