from django.views import View
from django.shortcuts import render, redirect
from Database.models import *
from django.db.models import F
from django.db import connections, connection
from django.http import JsonResponse
from django.contrib import messages

class PhoneExtnView(View):
    def get(self,request):
        
        Ext_Id = request.GET.get('ext_id')
                
        with connection.cursor() as cursor:
            # -------------------------- unit_dropdown data -----------------------
            cursor.execute(""" EXEC Proc_ESS_BindData 
                            @flag = %s """,['PayrollUnit'])

            dropdown_unit = [{cursor.description[i][0]: (value.strip() if isinstance(value, str) else value) for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # ------------------ Get Report Data -----------------------
            cursor.execute(""" EXEC ExtensionDropdown 'GetReport' """)
                        # @flag = %s, @UnitNAME = %s, @emp_code = %s """, ['GetReport', None, None])
            
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)}for row in cursor.fetchall()]
            
            # print(print)
            
            # ----------------------- Data Update -------------------------
            cursor.execute(""" select * from ExtensionDirectory where id = %s """,[Ext_Id])
            selected_data = [{cursor.description[i][0]: value for i, value in enumerate(row)}for row in cursor.fetchall()]           
            
            print(selected_data)
            # ---------------------------- [ Ajax for Dropdown Options ] --------------------------
            if call:= request.GET.get('call'):
                if call == 'get_emp':
                    unit = request.GET.get('unit')
                    
                    if unit:
                        # cursor.execute(""" EXEC Proc_ESS_BindData
                        #                     @flag = %s, @UnitNAME = %s """, ['PayrollDepartment',unit])
                        
                        # dropdown_dept = [{cursor.description[i][0]: value for i, value in enumerate(row)}for row in cursor.fetchall()]
                        
                        # -------------------------- emp_dropdown data -----------------------            
                        cursor.execute(""" EXEC Proc_ESS_Binddata 
                                    @flag = %s, @UnitNAME = %s """, ['PayrollEmployeeBind', unit])
                        
                        dropdown_emp = [{cursor.description[i][0]: value for i, value in enumerate(row)}for row in cursor.fetchall()]
                        
                        context = { 'dropdown_emp' : dropdown_emp }
                        
                        return JsonResponse(context,safe=False)
                    
                elif call == 'get_dropdown':
                    unit_code = request.GET.get('unit_code')
                    user_name = request.GET.get('user_name')
                    
                    if user_name and unit_code:
                        # -------------------------- dept_dropdown data -----------------------
                        cursor.execute(""" EXEC ExtensionDropdown 
                                    @flag = %s, @UnitNAME = %s, @emp_code = %s """, ['EmployeeDepartment', unit_code, user_name])
                        
                        dropdown_dept = [{cursor.description[i][0]: value for i, value in enumerate(row)}for row in cursor.fetchall()]
                        
                        
                        # -------------------------- desg_dropdown data -----------------------
                        cursor.execute(""" EXEC ExtensionDropdown 
                                    @flag = %s, @UnitNAME = %s, @emp_code = %s """, ['EmployeeDesignation', unit_code, user_name])
                        
                        dropdown_desg = [{cursor.description[i][0]: value for i, value in enumerate(row)}for row in cursor.fetchall()]
                    
                        context = { 'dropdown_dept' : dropdown_dept, 'dropdown_desg': dropdown_desg }
                        
                        return JsonResponse(context,safe=False)

                    
        search_indices = list(range(8))
        
        context = {
            "base_rights" : request.base_rights,
            'dropdown_unit' : dropdown_unit,
            'search_indices' : search_indices,
            'report_data' : report_data,
            'selected_data' : selected_data[0] if selected_data else [],
            "show_input_block": True,
        }
        return render(request,'extension_list.html',context)
    
    def post(self, request):
        
        ext_id = request.POST.get('ext_id')
        unit_code = request.POST.get('unit_code')
        user_name = request.POST.get('user_name')
        dept_code = request.POST.get('dept_code')
        desg_code = request.POST.get('desg_code')
        ext_no = request.POST.get('ext_no')
        mob_no = request.POST.get('mob_no')
        email = request.POST.get('email') or None
        status = request.POST.get('status') or 1
        
        with connection.cursor() as cursor:
            if not ext_id:
                insert = """ insert into ExtensionDirectory(EmpCode, Ext_No, Mobile_No, Email_Id, Unit_Code, Dept_Code, Desg_Code, Status) 
                            values(%s, %s, %s, %s, %s, %s, %s, %s) """
                            
                cursor.execute(insert, (user_name, ext_no, mob_no, email, unit_code, dept_code, desg_code, status))
                messages.success(request, 'Saved Succesfully')
                
            else:
                
                update = """ update ExtensionDirectory set EmpCode = %s, Ext_No = %s, Mobile_No = %s, Email_Id = %s, 
                                    Unit_Code = %s, Dept_Code = %s, Desg_Code = %s, Status = %s where Id = %s """
                
                cursor.execute(update, (user_name, ext_no, mob_no, email, unit_code, dept_code, desg_code, status, ext_id))
                messages.warning(request, 'Updated Succesfully')
        return redirect("ExtensionListPage")