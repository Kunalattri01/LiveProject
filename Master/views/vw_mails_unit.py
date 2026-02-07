from django.shortcuts import render, redirect
from django.views import View
from django.db.models import F
from Database.models import *
from django.db import connection
from django.contrib import messages
from datetime import date

class UnitsMailView(View):
    
    def get(self, request):
        
        Unit_Id = request.GET.get('Unit_Id')
        
        dropdown_unit = GlobalPermissions.objects.filter(deleted = False, perm_type = "Unit", 
                    user_id = request.session.get('userid')).values("unit_code",
                    unit_name=F('unit_code__unit_name')).order_by('unit_code__unit_name')
                    
        with connection.cursor() as cursor:
            
            
            # -------------------------- [ Selected data for Updation ] -------------------------------
            sql_selected = """ Select Mt.UNIT_ID, Mt.UNIT_CODE, Mt.UNIT_NAME, Mt.UNIT_STATUS, Mt.ADDRESS, Mt.UNIT_TYPE, Mt.GM_MAIL, Mt.PPM_MAIL_TO, 
                                CASE 
                                    WHEN Mt.UNIT_PROD = 'P' THEN 'PRODUCTION'
                                    ELSE ''
                                    END AS UNIT_PROD, 
                                Mt.UNIT_ENTRY_BY
                                from UNIT_MAILS_MT Mt
								WHERE Mt.UNIT_ID = %s  """
            cursor.execute(sql_selected, (Unit_Id, ))
            selected_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
            # -------------------------- [ full table_record ] -------------------------------
            sql_mails = """ Select Mt.UNIT_ID, Mt.UNIT_CODE, Mt.UNIT_NAME, Mt.UNIT_STATUS, Mt.ADDRESS, Mt.UNIT_TYPE, Mt.GM_MAIL, Mt.PPM_MAIL_TO, 
                                CASE 
                                    WHEN Mt.UNIT_PROD = 'P' THEN 'PRODUCTION'
                                    ELSE ''
                                    END AS UNIT_PROD, 
                                Mt.UNIT_ENTRY_BY, FORMAT(Mt.UNIT_ENTRY_DATE, 'dd-MMM-yy') AS UNIT_ENTRY_DATE, Mt.UNIT_UPDATE_BY, FORMAT(Mt.UNIT_UPDATE_DATE, 'dd-MMM-yy') AS UNIT_UPDATE_DATE, E.EmpName, E1.EmpName as EmpName_2
                                from UNIT_MAILS_MT Mt
								JOIN EmployeeDetails E on Mt.UNIT_ENTRY_BY = E.EmpCode
								LEFT JOIN EmployeeDetails E1 on Mt.UNIT_UPDATE_BY = E1.EmpCode """
                                
            cursor.execute(sql_mails)
            Mails_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
        search_indices = list(range(12))
    
        context = {
            "base_rights" : request.base_rights,
            "show_input_block": True,
            'dropdown_unit' : dropdown_unit,
            # 'dropdown_merchant' : dropdown_merchant,
            # "dropdown_fabric": dropdown_fabric,
            "Mails_data": Mails_data,
            "selected_data": selected_data,
            # "head_merchant":head_merchant,
            'search_indices' : search_indices,
            # # "country": country,
        }
        
        return render(request, "mails_unit.html", context)
    
    def post(self, request):
        
        entry_by = request.session.get('userid')
        entry_on = date.today()
        
        unit_id = request.POST.get('Unit_Id', '').strip()
        unit_code = request.POST.get('unit_code', '').strip()
        gm_mail_to = request.POST.get('gm_mail_to', '').strip()
        ppm_mail_to = request.POST.get('ppm_mail_to', '').strip()
        active = request.POST.get('active', '').strip()

        unit_name = Unit.objects.filter(unit_code = unit_code).values('unit_name').first()
        unit_name = unit_name['unit_name']
        
        unit_Address = Unit.objects.filter(unit_code = unit_code).values('unit_address1').first()
        unit_Address = unit_Address['unit_address1']
        
        unit_type = Unit.objects.filter(unit_code = unit_code).values('unit_type').first()
        unit_type = 'HO' if unit_type['unit_type'] == 'H' else 'UNIT'
        
        unit_prod = Unit.objects.filter(unit_code = unit_code).values('unit_type').first()
        unit_prod = None if unit_prod['unit_type'] == 'H' else unit_prod['unit_type']
        
        
        print('Unit_Id:', unit_id)
        print('Unit Code:', unit_code)
        print('GM Mail To:', gm_mail_to)
        print('PPM Mail To:', ppm_mail_to)
        print('active:', active)
        print('unit_name:', unit_name)
        print('unit_Address:', unit_Address)
        print('unit_type:', unit_type)
        print('unit_prod:', unit_prod)
        print('entry_by:', entry_by)
        print('entry_on:', entry_on)

        with connection.cursor() as cursor:
            
            if not unit_id:
                
                sql_id = """ Select ISNULL(MAX(UNIT_ID) + 1, 1) as UNIT_ID FROM UNIT_MAILS_MT """
                cursor.execute(sql_id)
                unit_id = cursor.fetchone()[0]
                
                sql_insert = """ Insert into UNIT_MAILS_MT (UNIT_ID, UNIT_CODE, UNIT_NAME, UNIT_STATUS, ADDRESS, UNIT_TYPE, GM_MAIL, 
                                    PPM_MAIL_TO, UNIT_PROD, UNIT_ENTRY_BY, UNIT_ENTRY_DATE) 
                                    Values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """
                                    
                cursor.execute(sql_insert, (unit_id, unit_code, unit_name, active, unit_Address, unit_type, gm_mail_to, ppm_mail_to, unit_prod, entry_by ,entry_on))
                
                messages.success(request, 'Data has been Saved Successfully')
                
            else:
                
                sql_update = """ Update UNIT_MAILS_MT Set UNIT_CODE = %s, UNIT_NAME = %s, UNIT_STATUS = %s, ADDRESS = %s, UNIT_TYPE = %s, GM_MAIL = %s, 
                                    PPM_MAIL_TO = %s, UNIT_PROD = %s, UNIT_UPDATE_BY = %s, UNIT_UPDATE_DATE = %s Where UNIT_ID = %s """
                                    
                cursor.execute(sql_update, (unit_code, unit_name, active, unit_Address, unit_type, gm_mail_to, ppm_mail_to, unit_prod, entry_by, entry_on, unit_id))
                
                messages.success(request, 'Data has been Updated Successfully')

        
        return redirect('UnitsMailPage')