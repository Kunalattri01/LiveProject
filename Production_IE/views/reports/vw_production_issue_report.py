from django.views import View
from django.shortcuts import redirect, render
from datetime import datetime, timedelta
from django.db import connection
from django.db.models import F
from django.http import JsonResponse
from Database.models import * 

class ProductionIssueReportView(View):
    def get(self, request):
        
        from_date = request.GET.get('from_date') or datetime.now().date() - timedelta(30)
        to_date = request.GET.get('to_date') or datetime.now().date()
        style_no = request.GET.get('style_no') or ''
        order_no = request.GET.get('order_no') or '' 
        unit_code = request.GET.get('unit_code') or '' 
        vendor_code = request.GET.get('vendor_code') or '' 
        
        userid = request.session.get('userid')
        
        dropdown_unit = GlobalPermissions.objects.filter(deleted = False, perm_type = "Unit", user_id = userid).values("unit_code",unit_name=F('unit_code__unit_name')).order_by('unit_code__unit_name')
        unit_code_list = [row['unit_code'] for row in dropdown_unit]
        unit_code_str = ','.join([f"'{code}'" for code in unit_code_list])
        
        with connection.cursor() as cursor:
            
            # ------------------------------------- [ Ajax for selected Order & Buyer ] ---------------------
            if call:= request.GET.get('call'):
                if call == 'get_order':
                    if StyleNo := request.GET.get('StyleNo'):
                        
                        sql_order = """ select ORDER_NO from appsdata.dbo.order_st_mt where STYLE_NO = %s """
                        cursor.execute(sql_order,(StyleNo,))
                        dropdown_order = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(dropdown_order,safe = False)
                    
            # ------------------------------------- [ Main Report ] -------------------------------
            sql_report = f""" SELECT Mt.Issue_Date, Mt.Issue_No, Mt.Unit_Code, U.Unit_Name, Mt.Vendor_Code, V.VENDOR_NAME,  
                                CASE
                                    WHEN Mt.Issue_Type = 'F' THEN 'FRESH'
                                    WHEN Mt.Issue_Type = 'A' THEN 'ALTER'
                                    ELSE 'N/A'
                                END as Issue_Type,
                                Mt.Process_Id, P.Process_Type_Name as Process_Name, Mt.Challan_Date, Mt.Challan_No, Mt.Buyer_Code, 
                                B.Buyer_Name, Mt.Total_Amount, Mt.Net_Amount as Total_Net_Amount, 
                                Mt.Net_Amount - Mt.Total_Amount as Tax_Amount, Mt.Style_No, Mt.Order_No, Mt.Order_Qty, UPPER(E.EmpName) as UserName,
                                SUM(Dt.Issue_Qty) as Total_Issue_Qty
                            FROM Production_Issue_SZ_Mt Mt
                            JOIN Production_Issue_SZ_Dt Dt ON Mt.Issue_No = Dt.Issue_No
                            JOIN Unit U ON Mt.Unit_Code = U.Unit_Code
                            JOIN appsdata.dbo.APVENDOR_MT V ON Mt.Vendor_Code COLLATE SQL_Latin1_General_CP1_CI_AS = V.VENDOR_CODE
                            JOIN Buyer_Mt B ON Mt.Buyer_Code = B.App_Buyer_Code
                            JOIN ProcessType P ON Mt.Process_Id = P.Code_Id
                            JOIN EMPLOYEEDETAILS E ON Mt.Entry_by = E.EmpCode
                            WHERE Mt.Issue_Date BETWEEN '{from_date}' AND '{to_date}'
                                AND ('{style_no}' = '' OR Mt.Style_No = '{style_no}')
                                AND ('{order_no}' = '' OR Mt.Order_No = '{order_no}')
                                AND (
                                    '{unit_code}' = '' AND Mt.Unit_Code IN ({unit_code_str})
                                    OR Mt.Unit_Code = '{unit_code}'
                                )
                                AND ('{vendor_code}' = '' OR Mt.Vendor_Code = '{vendor_code}')
                            GROUP BY
                                Mt.Issue_Date, Mt.Issue_No, Mt.Unit_Code, U.Unit_Name, Mt.Vendor_Code, V.VENDOR_NAME, Mt.Issue_Type,
                                Mt.Process_Id, P.Process_Type_Name, Mt.Challan_Date, Mt.Challan_No,
                                Mt.Buyer_Code, B.Buyer_Name, Mt.Style_No, Mt.Order_No, Mt.Order_Qty, Mt.Total_Amount, Mt.Net_Amount, E.EmpName """
                                    
            cursor.execute(sql_report)
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            # ------------[ Special Rights ]-----------------------------
            rights = """ select P.Perm_Code, P.Perm_Name  from GlobalPermissions G
                            Join PermissionList P on G.Menu_Code = P.Menu_Code and G.Perm_Code = P.Perm_Code 
                            and G.Perm_Type = 'Other' and P.Active = 1 and P.Deleted = 0
                            where G.Menu_Code = 'MU0142' and G.Deleted = 0 and G.User_Id = %s """
            cursor.execute(rights, (userid,))
            rights_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            if rights_data:
                rights_data = [row['Perm_Code'] for row in rights_data]
                
            index_offset = 1 if 'Perm0410' in rights_data else 0
                
            
            # ---------------- [ Dropdown Styles ] -----------------------------------
            sql_style = """ select TRIM(BUYER_CODE) as BUYER_CODE, STYLE_NO, ORDER_NO from appsdata.dbo.order_st_mt where SHIPPED_STATUS = 'I' """
            cursor.execute(sql_style)
            dropdown_style = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # ---------------- [ Vendor Dropdown ] ----------------------------------
            sql_vendor = """ select VENDOR_CODE, VENDOR_NAME, ALTER_VENDOR_NAME, VENDOR_GROUP 
                                from appsdata.dbo.APVENDOR_MT 
                                where VEN_ACTIVE = 'Y' AND VENDOR_GROUP IN ('OH-WORK','INH-WORK','PR-WORK') """
            cursor.execute(sql_vendor)
            dropdown_vendor = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
        
        # ------------------------ [ for GrandTotal in the tfoot ]
        Order_Qty = 0
        Total_Issue_Qty = 0
        Total_Amount = 0
        Tax_Amount = 0
        Total_Net_Amount = 0
        
        for row in report_data:
            Order_Qty += row['Order_Qty']
            Total_Issue_Qty += row['Total_Issue_Qty']
            Total_Amount += row['Total_Amount']
            Tax_Amount += row['Tax_Amount']
            Total_Net_Amount += row['Total_Net_Amount']
            
        total_row = {
            'Issue_Date': '',
            'Issue_No': 'GRAND TOTAL',
            'Unit_Code': '',
            'Unit_Name': '',
            'Vendor_Code': '',
            'VENDOR_NAME': '',
            'Issue_Type': '',
            'Process_Id': '',
            'Process_Name': '',
            'Challan_Date': '',
            'Challan_No': '',
            'Buyer_Code': '',
            'Buyer_Name': '',
            'Style_No': '',
            'Order_No': '',
            'Order_Qty': Order_Qty,
            'Total_Issue_Qty': Total_Issue_Qty,
            'Total_Amount': Total_Amount,
            'Tax_Amount': Tax_Amount,
            'Total_Net_Amount': Total_Net_Amount,
            'UserName': ''
        }
            
           
        search_indices = list(range(17))
         
        context = {
            'base_rights': request.base_rights,
            'main_buttons': True,
            'to_date' : to_date,
            'from_date' : from_date,
            'dropdown_style': dropdown_style,
            'dropdown_vendor': dropdown_vendor,
            'dropdown_unit': dropdown_unit,
            'search_indices': search_indices,
            'report_data': report_data,
            'total_row': total_row,
            'rights_data': rights_data,
            'index_offset': index_offset
        }
        
        return render(request, 'reports/production_issue_report.html', context)
    
    def post(self, request):
        return redirect('ProductionIssueReportPage')