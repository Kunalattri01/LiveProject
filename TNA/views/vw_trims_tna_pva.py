from django.views import View
from django.shortcuts import render , redirect
from Database.models import * 
from django.db.models import F
from datetime import datetime, timedelta
import pandas as pd
from django.db import connections, connection, transaction
from django.contrib import messages
from django.http import JsonResponse

class TrimsTNAPVAView(View):
    def get(self,request):
        
        from_date = request.GET.get('from_date') or datetime.now().date() - timedelta(30)
        to_date = request.GET.get('to_date') or datetime.now().date()
        buyer_code = request.GET.get('buyer') or None
        
        dropdown_buyers = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",
                                user_id = request.session.get('userid')).values(app_buyer_code = F("buyer_code__app_buyer_code"), 
                                    buyer_name =F("buyer_code__buyer_name")).order_by('buyer_name')


        with connections['ORACLE'].cursor() as cursor:
            
            sql = f""" select O.AUTHENTICATE,O.ITEM_VERIFY_DATE, I.ITEM_GROUP, D.SUB_DESC AS ITEM_CODE, D.AVERAGE, D.RATE AS ITEM_PRICE, PD.PRICE AS PO_PRICE, d.UOM, O.ADJUSTED_QUANTITY AS REQ_QTY
                            ,NVL( SUM(DISTINCT PD.QUANTITY),0) AS PO_QTY, NVL(SUM(RD.QTY),0) AS RCV_QTY
                            ,V.VENDOR_NAME, PM.PO_NO, PM.PO_DATE, PD.UOM AS PO_UOM, D.ORDER_NO, D.STYLE_NO, B.BUYER_NAME, TRIM(S.BUYER_CODE) as BUYER_CODE, -- D.TRIM_SNO
                            (NVL(SUM(DISTINCT PD.QUANTITY),0) - NVL(SUM(RD.QTY),0)) AS BAL_QTY,
                            ROUND((NVL(SUM(RD.QTY), 0) / NVL(SUM(DISTINCT PD.QUANTITY), 1)) * 100 / 0.05) * 0.05 AS BAL_PERC, S.ORDER_DATE, S.DELIVERY_DATE
                        
                            From OM_TRIM_DT D
                            JOIN ITEM_MT I ON D.SUB_DESC=I.ITEM_CODE and i.item_group in('BUTTON','LACE','HANGER LOOP')
                            JOIN ORDER_ST_MT S ON S.ORDER_NO=D.ORDER_NO AND S.SHIPPED_STATUS='I'
                            JOIN BUYER_MT B ON TRIM(S.BUYER_CODE) = TRIM(B.BUYER_CODE)
                            LEFT JOIN ORDER_REQ O ON O.ORDER_NO = D.ORDER_NO AND O.SUB_DESCRIPTION=D.SUB_DESC AND I.ITEM_GROUP=O.ITEM_GROUP
                            LEFT JOIN po_dt PD ON D.ORDER_NO = PD.ORDER_NO AND D.SUB_DESC=PD.ITEM_CODE
                            LEFT JOIN PO_MT PM ON PD.PO_NO = PM.PO_NO
                            LEFT JOIN APVENDOR_MT V ON PM.VENDOR_CODE = V.VENDOR_CODE
                            LEFT JOIN RCV_ORD_DT RD ON D.SUB_DESC = RD.ITEM_CODE AND PD.ITEM_CODE=RD.ITEM_CODE AND PD.PO_NO=RD.PO_NO AND D.ORDER_NO=RD.ORDER_NO
                            WHERE 
                                trim(S.BUYER_CODE) = TRIM('{buyer_code}') AND S.ORDER_DATE >= TO_DATE('{from_date}', 'YYYY-MM-DD') and S.ORDER_DATE <= TO_DATE('{to_date}', 'YYYY-MM-DD')
                            GROUP BY 
                                I.ITEM_GROUP, D.SUB_DESC, D.AVERAGE, D.RATE, PD.PRICE, d.UOM, O.ADJUSTED_QUANTITY, V.VENDOR_NAME, PM.PO_NO, 
                                PM.PO_DATE, PD.UOM, I.BUY_UOM, D.ORDER_NO, D.STYLE_NO, O.AUTHENTICATE, O.ITEM_VERIFY_DATE,  -- D.TRIM_SNO
                                B.BUYER_NAME, S.BUYER_CODE, S.ORDER_DATE, S.DELIVERY_DATE
                            ORDER BY 
                                D.ORDER_NO """
                            
            cursor.execute(sql)
            report_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            order_no_list = list({row['ORDER_NO'] for row in report_data})  # Using a set comprehension for uniqueness
            order_no_str = ", ".join(f"'{o}'" for o in order_no_list)
            
            print('report_data : ', report_data)

        
        with connection.cursor() as cursor:
            
            if report_data:
                # -------------------------- [ Saved Trims TNA ] -------------------------- 
                sql_trims_tna = f""" SELECT ISNULL(Mt.Tna_Id, '') AS Tna_Id, Mt.BUYER_CODE, B.BUYER_NAME, Mt.STYLE_NO, Mt.ORDER_NO, Mt.Trims_Type as ITEM_GROUP, Mt.Entry_Date, E.EmpName,
                                        Dt.ITEM_CODE, MIN(Dt.Plan_Date) AS PLAN_START_DATE, MAX(Dt.Plan_Date) AS PLAN_END_DATE, ISNULL(SUM(Dt.Plan_Qty), 0) AS PLAN_QTY
                                        FROM Trims_TNA_Mt Mt
                                        JOIN Trims_TNA_Dt Dt ON Mt.Tna_Id = Dt.Tna_Id
                                        JOIN Buyer_Mt B ON Mt.BUYER_CODE = B.App_Buyer_Code
                                        JOIN EmployeeDetails E ON Mt.Entry_by = E.EmpCode
                                        where 
                                            Mt.ORDER_NO IN ({order_no_str})
                                        GROUP BY
                                            Mt.Tna_Id, Mt.BUYER_CODE, B.BUYER_NAME, Mt.STYLE_NO, Mt.ORDER_NO, Mt.Trims_Type, Mt.Entry_Date, E.EmpName, Dt.ITEM_CODE """
                                        
                cursor.execute(sql_trims_tna)
                trims_tna_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]

            cursor.close()
            
            # print('trims_tna_data : ', trims_tna_data)

        if report_data:
            df_report = pd.DataFrame(report_data)
            
            if trims_tna_data:
                df_saved = pd.DataFrame(trims_tna_data)
                
                df_report = df_report.merge(df_saved, on=['BUYER_CODE', 'STYLE_NO', 'ORDER_NO', 'ITEM_GROUP', 'ITEM_CODE', 'BUYER_NAME'], how='left')
                
            df_report = df_report.fillna(0)
            
            # Prioritize rows with Tna_Id (assumes Tna_Id is a column from trims_tna_data)
            if 'Tna_Id' in df_report.columns:
                df_report['has_tna'] = df_report['Tna_Id'] != 0  # or use .notna() if you prefer
                df_report = df_report.sort_values(by=['has_tna', 'ORDER_NO'], ascending=[False, True])
                df_report = df_report.drop(columns=['has_tna'])
        
            report_data = df_report.to_dict(orient='records')
            
        # print('report_data :', report_data)
        
        search_indices = list(range(19))
        col_indices = list(range(3))
        
        context = {
            'base_rights': request.base_rights,
            'main_buttons': True,
            'search_indices' : search_indices,
            'col_indices' : col_indices,
            'dropdown_buyers':dropdown_buyers,
            'from_date': from_date,
            'to_date': to_date,
            'report_data': report_data,
        }
        
        return render(request, "trims_tna_pva.html", context)
    
    def post(self, request):
        
        return redirect('TrimsTNAPVAPage')