from django.views import View
from django.shortcuts import render, redirect
from Database.models import *
from django.db.models import F
from django.db import connection
from django.http import JsonResponse
from datetime import datetime, timedelta, date
import json

class RequirementReportView(View):
    def get(self, request):
        
        entry_by = request.session['userid']
        entry_on = datetime.now()
        
        current_date = date.today()
        
        from_date =  request.GET.get('from_date') or datetime.now().date() - timedelta(30)
        to_date =  request.GET.get('to_date') or datetime.now().date()
        
        unit_code = request.GET.get('unit_code') or None
        req_type = int(request.GET.get('req_type')) if request.GET.get('req_type') else request.GET.get('req_type')
        
        # ------------[ unit dropdown ]--------------------
        unit_data = GlobalPermissions.objects.filter(deleted = False,perm_type = "Unit", 
                    user_id = request.session.get('userid')).values("unit_code",unit_name=F('unit_code__unit_name')).order_by(
                                'unit_code__unit_name')
        
        with connection.cursor() as cursor:
            
            # ------------[ Special Rights ]-----------------------------
            rights = """ select P.Perm_Code, P.Perm_Name  from GlobalPermissions G
                            Join PermissionList P on G.Menu_Code = P.Menu_Code and G.Perm_Code = P.Perm_Code 
                            and G.Perm_Type = 'Other' and P.Active = 1 and P.Deleted = 0
                            where G.Menu_Code = 'MU0120' and G.Deleted = 0 and G.User_Id = %s """
            cursor.execute(rights, (entry_by,))
            rights_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            if rights_data:
                rights_data = [row['Perm_Code'] for row in rights_data]

            # ------------[ Requirement Type dropdown ]--------------------
            sql = """ select R.Req_Type_Code, R.Req_Name from GlobalPermissions G
                        join PermissionList P on G.Menu_Code = P.Menu_Code and P.Perm_Code = G.Perm_Code
                        join Requirement_Type R on P.Perm_Name = R.Req_Name
                        where G.Deleted = 0 and  P.Deleted = 0 and P.Active = 1 and G.User_Id = %s """
                        
            cursor.execute(sql,(entry_by,))
            req_dropdown = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]

            # ------------------------ main report -------------------------
            thead = ['Thead']
            report_data = []
            
            common_thead = [ 'Remarks', 'GM Approval Status', 'GM Approval Date', 'GM Approve By', 'MGT Approval Status', 'MGT Approval Date', 
                                'MGT Approve By', 'Closed Approval Status', 'Closed Approval Date', 'Closed Approve By', 'Entry By', 'Entry_On' ]
            
            if 'Perm0374' not in rights_data:
                common_thead.remove('GM Approval Status')
                
            if 'Perm0375' not in rights_data:
                common_thead.remove('MGT Approval Status')
                
            if 'Perm0376' not in rights_data:
                common_thead.remove('Closed Approval Status')
            
            if req_type == 1:
                thead = [ '#', 'Unit', 'Req Type', 'Req Code', 'Machine Type', 'Machine No', 'Machine Parts Name', 'UOM', 'QTY', 'Parts Rate', 'Last Req Date', 'Last Req Qty' ]
                thead = thead + common_thead
                
            elif req_type == 2:
                thead = [ '#', 'Unit', 'Req Type', 'Req Code', 'Item Group', 'Item SubGroup', 'Item Code', 'UOM', 'QTY',  'Rate', 'Last Req Date', 'Last Req Qty' ]
                thead = thead + common_thead
                
            elif req_type == 3:
                thead = [ '#', 'Unit', 'Req Type', 'Req Code', 'Department From', 'Department To', 'Requirement' ]
                thead = thead + common_thead
            
            if unit_code and req_type:
                
                sql = """ select M.Requirement_Code, M.Unit_Code, U.Unit_Name, M.Req_Type_Code, R.Req_Name, M.Entry_By, E.EmpName, M.Entry_On, D.Id as Dt_Id,
                                D.Mc_Type_Code, T.Machine_Type, D.Machine_No, D.Mc_Parts_Code, P.Parts_Name, D.Item_Code, D.Item_Group, D.Item_Sub_Group, D.Item_Code, 
                                D.Department_From, Dep.Dept_Name as Dept_From_Name, D.Department_To, Dep1.Dept_Name as Dept_To_Name,
                                D.Requirement, D.UOM_Id, UM.UOM, D.Quantity, D.Parts_Rate, D.Remarks, D.Last_Requirement_Date, D.Last_Requirement_Qty, D.GM_Approval_Status, 
                                D.GM_Approve_Date, D.GM_Approve_By, E1.EmpName as GM_Approve_Name, D.MGT_Approval_Status, D.MGT_Approve_Date, D.MGT_Approve_By, 
                                E2.EmpName as MGT_Approve_Name, D.Closed_Status, D.Closed_Date, D.Closed_By, E3.EmpName as Closed_By_Name
                            from Machine_Requirement_Mt M
                            JOIN Machine_Requirement_Dt D ON M.Requirement_Code = D.Requirement_Code AND M.Req_Type_Code = D.Req_Type_Code
                            JOIN Unit U on M.Unit_Code = U.Unit_Code
                            JOIN Requirement_Type R on M.Req_Type_Code = R.Req_Type_Code
                            JOIN EmployeeDetails E ON M.Entry_By = E.EmpCode
                            LEFT JOIN Machine_Type T ON D.Mc_Type_Code = T.Mc_Type_Code
                            LEFT JOIN Machine_Parts P ON D.Mc_Type_Code = P.Mc_Type_Code AND D.Mc_Parts_Code = P.Mc_Parts_Code
                            LEFT JOIN Department Dep ON D.Department_From = Dep.Dept_Code
                            LEFT JOIN Department Dep1 ON D.Department_To = Dep1.Dept_Code
                            LEFT JOIN UOM UM ON D.UOM_Id = UM.Id
                            left JOIN EmployeeDetails E1 ON D.GM_Approve_By = E1.EmpCode
                            left JOIN EmployeeDetails E2 ON D.MGT_Approve_By = E2.EmpCode
                            left JOIN EmployeeDetails E3 ON D.Closed_By = E3.EmpCode
                            where CAST(M.Entry_On as Date) BETWEEN %s and %s and
                            M.Req_Type_Code = %s and (%s IS NULL OR M.Unit_Code = %s) """
                            
                # cursor.execute(sql,(req_type,from_date,to_date,  unit_code, unit_code))
                cursor.execute(sql, (from_date, to_date, req_type, unit_code, unit_code))
                # cursor.execute(sql)
                report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                
                
            if call:= request.GET.get('call'):
                if call == 'update_approval':
                    req_code = request.GET.get('req_code')
                    req_item = request.GET.get('req_item')
                    approval_by = request.GET.get('approval_by')
                    approve_count = request.GET.get('approve_count')
                    
                    if req_code and req_item and approval_by and approve_count:
                        
                        if approve_count == 'selected':
                            
                            if approval_by == 'GM':
                                update = """ update Machine_Requirement_Dt set GM_Approval_Status = 1, GM_Approve_By = %s, GM_Approve_Date = %s 
                                                where Requirement_Code = %s and Id = %s """
                                
                                context = { 'status': 1, 'approved_by': approval_by, 'approve_count': approve_count, 'msg': 'GM Approval Status Has Been Updated Successfully' }
                                
                                
                            elif approval_by == 'MGT':
                                update = """ update Machine_Requirement_Dt set MGT_Approval_Status = 1, MGT_Approve_By = %s, MGT_Approve_Date = %s 
                                                where Requirement_Code = %s and Id = %s """
                                
                                context = { 'status': 1, 'approved_by': approval_by, 'approve_count': approve_count, 'msg': 'Management Approval Status Has Been Updated Successfully' }
                                
                                
                            elif approval_by == 'CLS':
                                update = """ update Machine_Requirement_Dt set Closed_Status = 1, Closed_By = %s, Closed_Date = %s 
                                                where Requirement_Code = %s and Id = %s """
                                
                                context = { 'status': 1, 'approved_by': approval_by, 'approve_count': approve_count, 'msg': 'Close Status Has Been Updated Successfully' }
                                
                                
                            cursor.execute(update,(entry_by, entry_on, req_code, req_item))
                            
                            return JsonResponse(context, safe=False)
                                
                        elif approve_count == 'all':
                            
                            if approval_by == 'GM':
                                update = """ update Machine_Requirement_Dt set GM_Approval_Status = 1, GM_Approve_By = %s, GM_Approve_Date = %s 
                                                where Requirement_Code = %s """
                                                
                                context = { 'status': 1, 'approved_by': approval_by, 'approve_count': approve_count, 'msg': 'GM Approval Status Has Been Updated Successfully' }
                                
                            elif approval_by == 'MGT':
                                update = """ update Machine_Requirement_Dt set MGT_Approval_Status = 1, MGT_Approve_By = %s, MGT_Approve_Date = %s 
                                                where Requirement_Code = %s """
                                
                                context = { 'status': 1, 'approved_by': approval_by, 'approve_count': approve_count, 'msg': 'Management Approval Status Has Been Updated Successfully' }
                                
                            elif approval_by == 'CLS':
                                update = """ update Machine_Requirement_Dt set Closed_Status = 1, Closed_By = %s, Closed_Date = %s 
                                                where Requirement_Code = %s """
                                                
                                context = { 'status': 1, 'approved_by': approval_by, 'approve_count': approve_count, 'msg': 'Close Status Has Been Updated Successfully' }

                            cursor.execute(update,(entry_by, entry_on, req_code))
                            
                            return JsonResponse(context, safe=False)
  
                        
        search_indices = list(range(len(thead)))

        context = {
            "base_rights" : request.base_rights,
            "rights_data" : rights_data,
            'from_date' : from_date,
            'to_date' : to_date,
            "current_date": current_date,
            'main_buttons' : True,
            "unit_data": unit_data,
            "req_dropdown": req_dropdown,
            "table_head": thead,
            "search_indices": search_indices,
            "report_data": report_data,
        }
        
        return render(request,'./report/requirement_report_new.html',context)
    
    def post(self,request):
        
        return redirect('RequirementReportPage')