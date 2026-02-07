from django.views import View
from django.shortcuts import render, redirect
from Database.models import *
from django.db.models import F
from django.db import connection
from django.http import JsonResponse
from datetime import datetime, timedelta, date
import json

class RequirementPrintView(View):
    def get(self, request):
        
        unit_code = request.GET.get('unit')
        req_type = int(request.GET.get('req_type'))
        from_date = request.GET.get('from_date')
        to_date = request.GET.get('to_date')
        
        thead = []
        
        if req_type == 1:
            thead = ['Machine No', 'Parts Name', 'Quantity', 'UOM', 'Last Qty', 'Last Date', 'Description', 'Price (Per/unit)', 'Total', 'MGT Status']
        
        elif req_type == 2:
            thead = ['Item Grp', 'Item SubGrp', 'Item Name', 'Quantity', 'UOM', 'Last Qty', 'Last Date', 'Description', 'Price (Per/unit)', 'Total', 'MGT Status']
            
        elif req_type == 3:
            thead = ['Department From', 'Department To', 'Requirement', 'Description', 'MGT Status']
        
        with connection.cursor() as cursor:           
        
            report = """ select M.Requirement_Code, M.Unit_Code, U.Unit_Name, M.Req_Type_Code, R.Req_Name, 
                        CAST(M.Entry_On as date) as Entry_Date, E.EmpName, UM.UOM,
                        D.Mc_Type_Code, T.Machine_Type, D.Machine_No, D.Mc_Parts_Code, P.Parts_Name,  D.Quantity, D.Parts_Rate, D.Remarks, D.Item_Code, 
                        D.Item_Group, D.Item_Sub_Group,
                        D.Last_Requirement_Date, D.Last_Requirement_Qty, D.Department_From, Dep.Dept_Name as Dept_From_Name, D.Department_To, Dep1.Dept_Name as Dept_To_Name, 
                        D.Requirement,D.MGT_Approval_Status, D.MGT_Approve_Date, D.MGT_Approve_By, 
                        E2.EmpName as MGT_Approve_Name, D.Closed_Status, D.Closed_Date, D.Closed_By, E3.EmpName as Closed_By_Name, D.GM_Approval_Status, 
                        D.GM_Approve_Date, D.GM_Approve_By, E1.EmpName as GM_Approve_Name
                        from Machine_Requirement_Mt M
                        JOIN Machine_Requirement_Dt D ON M.Requirement_Code = D.Requirement_Code AND M.Req_Type_Code = D.Req_Type_Code
                        JOIN Unit U on M.Unit_Code = U.Unit_Code
                        JOIN EmployeeDetails E ON M.Entry_By = E.EmpCode
                        JOIN Requirement_Type R on M.Req_Type_Code = R.Req_Type_Code
                        LEFT JOIN Machine_Type T ON D.Mc_Type_Code = T.Mc_Type_Code
                        LEFT JOIN UOM UM ON D.UOM_Id = UM.Id
                        LEFT JOIN Machine_Parts P ON D.Mc_Type_Code = P.Mc_Type_Code AND D.Mc_Parts_Code = P.Mc_Parts_Code
                        LEFT JOIN Department Dep ON D.Department_From = Dep.Dept_Code
                        LEFT JOIN Department Dep1 ON D.Department_To = Dep1.Dept_Code
                        left JOIN EmployeeDetails E1 ON D.GM_Approve_By = E1.EmpCode
                        left JOIN EmployeeDetails E2 ON D.MGT_Approve_By = E2.EmpCode
                        left JOIN EmployeeDetails E3 ON D.Closed_By = E3.EmpCode
                        where CAST(M.Entry_On as Date) BETWEEN %s and %s and
                        M.Req_Type_Code = %s and  M.Unit_Code = %s """
                        
            cursor.execute(report, (from_date, to_date, req_type, unit_code))
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
        
        data = []
        
        for row in report_data:
            is_exists = False
            
            for item in data:
                if row['Requirement_Code'] == item['Req_Code']:
                    is_exists = True
                    # Add calculated total to the row
                    row['Total'] = row['Parts_Rate'] * row['Quantity'] if (row['Parts_Rate'] and row['Quantity']) else 0
                    item['details'].append(row)
                    
                    # if (
                    #     not item.get('approval_dtls') or
                    #     not item['approval_dtls'][0].get('GM_Approve_Date') or
                    #     not item['approval_dtls'][0].get('GM_Approve_Name')
                    # ):
                    #     item['approval_dtls'] = [{
                    #         'Entry_Date': row['Entry_Date'],
                    #         'Entry_by': row['EmpName'],
                    #         'GM_Approve_Date': row['GM_Approve_Date'],
                    #         'GM_Approve_Name': row['GM_Approve_Name'],
                    #     }]
                        
                        
                    # if (
                    #     not item.get('approval_dtls') or
                    #     not item['approval_dtls'][0].get('MGT_Approve_Date') or
                    #     not item['approval_dtls'][0].get('MGT_Approve_Name')
                    # ):
                    #     item['approval_dtls'] = [{
                    #         'Entry_Date': row['Entry_Date'],
                    #         'Entry_by': row['EmpName'],
                    #         'MGT_Approve_Date': row['MGT_Approve_Date'],
                    #         'MGT_Approve_Name': row['MGT_Approve_Name'],
                    #     }]
                    # break
                    
                    approval = item.get('approval_dtls', [{}])[0]

                    if not approval.get('GM_Approve_Date') or not approval.get('GM_Approve_Name'):
                        approval['GM_Approve_Date'] = row['GM_Approve_Date']
                        approval['GM_Approve_Name'] = row['GM_Approve_Name']
                        approval['Entry_Date'] = row['Entry_Date']
                        approval['Entry_by'] = row['EmpName']

                    if not approval.get('MGT_Approve_Date') or not approval.get('MGT_Approve_Name'):
                        approval['MGT_Approve_Date'] = row['MGT_Approve_Date']
                        approval['MGT_Approve_Name'] = row['MGT_Approve_Name']
                        approval['Entry_Date'] = row['Entry_Date']
                        approval['Entry_by'] = row['EmpName']

                    item['approval_dtls'][0] = approval  # Ensure the updated dict is saved back
                    break

            if not is_exists:
                row['Total'] = row['Parts_Rate'] * row['Quantity'] if (row['Parts_Rate'] and row['Quantity']) else 0
                
                data.append({
                    'Req_Code': row['Requirement_Code'],
                    'Req_Date': row['Entry_Date'],
                    'Unit_Name': row['Unit_Name'],
                    'approval_dtls' : [{
                        'Entry_Date': row['Entry_Date'],
                        'Entry_by': row['EmpName'],
                        'GM_Approve_Date': row['GM_Approve_Date'],
                        'GM_Approve_Name': row['GM_Approve_Name'],
                        'MGT_Approve_Date': row['MGT_Approve_Date'],
                        'MGT_Approve_Name': row['MGT_Approve_Name'],
                    }],
                    'details': [row]
                })
            
            
        print('report_data',data)
       

        context = {
            "base_rights" : request.base_rights,
            'thead' : thead,
            'final_data' : data,
        }
        
        return render(request,'./print_req_sheet.html',context)
    
    def post(self,request):
        
        return redirect('RequirementPrintPage')