from django.views import View
from django.shortcuts import render, redirect
from Database.models import *
from datetime import datetime, timedelta
from django.db.models import F
from django.db import connection, connections

class AuditReportView(View):
    def get(self,request):
        
        from_date = request.GET.get('from_date') or datetime.now().date() - timedelta(30)
        to_date = request.GET.get('to_date') or datetime.now().date()
        buyer_code = request.GET.get('buyer') or ''
        unit_code = request.GET.get('unit') or ''
        
        
        dropdown_buyers = Buyer_Mt.objects.filter(active = True).values('buyer_code','buyer_name','app_buyer_code').order_by('buyer_name')
        dropdown_units = GlobalPermissions.objects.filter(deleted = False,perm_type = "Unit",user_id = request.session.get('userid')).values("unit_code",unit_name=F('unit_code__unit_name')).order_by('unit_code__unit_name')
        
        unit_code_list = [row['unit_code'] for row in dropdown_units]
        unit_code_str = ', '.join(f"'{o}'" for o in unit_code_list)

        # print('dropdown_units', units_tuple)
        search_indices = list(range(18))
        
        # print('from_date',from_date)
        # print('to_date',to_date)
        # print('buyer_code',buyer_code)
        # print('unit_code',unit_code)
        
        with connection.cursor() as cursor:
            # sql_report = """ select AUDIT_TYPE, AUDIT_DATE, BUYER_CODE, STYLE_NO, ORDER_NO, UNIT_CODE, QTY, INSP_TYPE,
            #                 AUDIT_RESULT, REMARKS, FILE_NAME, FILE_NAME2, ENTRY_BY, ENTRY_DATE from final_inspection_Ext 
            #                 where ENTRY_DATE >= %s and ENTRY_DATE <= %s """
            
            sql_report = f""" select 
                                CASE 
                                    WHEN F.AUDIT_TYPE = 'INH' THEN 'INHOUSE AUDIT'
                                    WHEN F.AUDIT_TYPE = 'EX' THEN 'EXTERNAL AUDIT'
                                    WHEN F.AUDIT_TYPE = 'TH' THEN 'THIRD PARTY AUDIT'
                                END AS AUDIT_TYPE,
                                CASE 
                                    WHEN F.AUDIT_RESULT = 'P' THEN 'Pass'
                                    WHEN F.AUDIT_RESULT = 'F' THEN 'Fail' 
                                END AS AUDIT_RESULT,
                                F.Audit_No, F.AUDIT_DATE, A.PARTY_NAME,
                                F.BUYER_CODE, B.BUYER_NAME, F.STYLE_NO, F.ORDER_NO, F.UNIT_CODE, U.Unit_Name, F.QTY, F.INSP_TYPE, I.INSEPCTION_TYPE,
                                F.REMARKS, 
                                RIGHT(F.FILE_NAME, CHARINDEX('/', REVERSE(F.FILE_NAME)) - 1) AS FILE_NAME,
                                RIGHT(F.FILE_NAME2, CHARINDEX('/', REVERSE(F.FILE_NAME2)) - 1) AS FILE_NAME2,
                                F.ENTRY_BY, E.EmpName ,F.ENTRY_DATE
                                from final_inspection_Ext F
                                join Buyer_Mt B ON F.BUYER_CODE = B.App_Buyer_Code 
                                join Unit U ON F.UNIT_CODE = U.Unit_Code
                                JOIN EmployeeDetails E ON F.Entry_By = E.EmpCode 
                                JOIN INSPECTION_TYPE I ON F.INSP_TYPE = I.Id
                                LEFT JOIN Audit_Party A ON F.PARTY_CODE = A.PARTY_CODE
                                where CAST(F.ENTRY_DATE AS DATE) >= '{from_date}' and CAST(F.ENTRY_DATE AS DATE) <= '{to_date}' 
                                AND F.UNIT_CODE IN ({unit_code_str})
                                AND (('{unit_code}' = '' OR '{unit_code}' IS NULL) OR F.Unit_Code = '{unit_code}')
                                AND (('{buyer_code}' = '' OR '{buyer_code}' IS NULL) OR F.BUYER_CODE = '{buyer_code}')
                                ---AND ('{unit_code}' IS NULL OR F.Unit_Code = '{unit_code}')  
                                ---AND ('{buyer_code}' IS NULL OR F.BUYER_CODE = '{buyer_code}') """
                            
            # cursor.execute(sql_report,(from_date,to_date,unit_code,buyer_code))
            # cursor.execute(sql_report, (from_date, to_date, unit_code, unit_code, buyer_code, buyer_code))
            cursor.execute(sql_report)

            # cursor.execute(sql_report)
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            # print('report_data',report_data)
            # print('from_date',from_date)
            # print('to_date',to_date)
            
            cursor.close()
        
        context = {
            "main_buttons":True,
            'base_rights': request.base_rights,
            "from_date":from_date,
            "to_date":to_date,
            "dropdown_buyers":dropdown_buyers,
            "dropdown_units":dropdown_units,
            "report_data":report_data, 
            # "buyer_names":json.dumps(buyer_names),
            # "quantity_sum":json.dumps(quantity_sum),
            'search_indices':search_indices,
        }
        
        return render(request,'external_audit_report.html',context)
    
    
    def post(self,request):
        return redirect('AuditReportPage')