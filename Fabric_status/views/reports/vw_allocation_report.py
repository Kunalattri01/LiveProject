from django.views import View
from django.shortcuts import render, redirect
from django.db import connections, connection
from django.http import JsonResponse
from datetime import datetime, timedelta
from django.contrib import messages
import pandas as pd

class BulkAllocationReportView(View):
    def get(self, request):
        
                    
        from_date =  request.GET.get('from_date') or datetime.now().date() - timedelta(30)
        to_date =  request.GET.get('to_date') or datetime.now().date()
            
        with connections['ORACLE'].cursor() as cursor:
            
            sql_ = """  SELECT MT.RCV_NO, MT.RCV_DATE, DT.PO_NO 
                        FROM RECEIVE_MT MT
                        JOIN RECEIVE_DT DT ON MT.RCV_NO = DT.RCV_NO
                        WHERE MT.RCV_DATE BETWEEN %s AND %s 
                        ORDER BY DT.PO_NO """
                        
            cursor.execute(sql_, (from_date, to_date))
            dropdown_po = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
            sql_report = """ SELECT MT.RCV_NO, MT.RCV_DATE, MT.VENDOR_CODE, DT.PO_NO, DT.ITEM_CODE, DT.QTY AS RCV_QTY, PD.QUANTITY AS PO_QTY, P.PO_DATE, V.VENDOR_NAME
                                FROM RECEIVE_MT MT
                                JOIN RECEIVE_DT DT ON MT.RCV_NO = DT.RCV_NO
                                JOIN PO_MT P ON DT.PO_NO = P.PO_NO AND P.IS_BULK='Y'
                                JOIN PO_DT PD ON DT.PO_NO =PD.PO_NO AND DT.ITEM_CODE = PD.ITEM_CODE 
                                JOIN APVENDOR_MT V ON MT.VENDOR_CODE = V.VENDOR_CODE
                                WHERE DT.ITEM_CODE IN(SELECT ITEM_CODE FROM ITEM_MT WHERE ITEM_GROUP='FABRIC')
                                AND MT.RCV_DATE BETWEEN %s AND %s 
                                ORDER BY DT.PO_NO, MT.VENDOR_CODE, DT.ITEM_CODE """
                                
            cursor.execute(sql_report, (from_date, to_date))
            report_data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]

            po_no_list = set(row['PO_NO'] for row in report_data)
            po_no_str = ', '.join(f"'{order}'" for order in po_no_list)
        
        with connection.cursor() as cursor:
            
            if call := request.GET.get('call'):
                if call == 'allocate_dtls':
                    
                    po_no = request.GET.get('po_no')
                    item_code = request.GET.get('item_code')
                    
                    if po_no and item_code:
                        sql_allocation = """ Select Mt.PO_No, Mt.Item_Code, Mt.Buyer_Code, B.Buyer_Name, Mt.Style_No, Mt.Order_No, Mt.Allocate_Qty, FORMAT(Mt.Entry_On, 'dd-MMM-yy') as Allocation_On , Mt.Entry_By, E.EmpName
                                                from Bulk_Allocation_Mt Mt
                                                JOIN Buyer_Mt B ON Mt.Buyer_Code = B.App_Buyer_Code
                                                JOIN EmployeeDetails E ON Mt.Entry_By = E.EmpCode
                                                where Mt.PO_No = %s and Mt.Item_Code = %s """
                                    
                        cursor.execute(sql_allocation, (po_no, item_code))
                        allocation_data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(allocation_data, safe=False)
            
            
            sql_saved = f""" Select SUM(Allocate_Qty) as Allocate_Qty, PO_NO, ITEM_CODE 
                                from Bulk_Allocation_Mt 
                                where PO_No IN ({po_no_str}) Group by PO_No, Item_Code """
            cursor.execute(sql_saved)
            saved_data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]

            cursor.close()
        
        df_report = pd.DataFrame(report_data)
        df_saved = pd.DataFrame(saved_data)
        
        if saved_data:
            df_merged = df_report.merge(df_saved, on=['PO_NO', 'ITEM_CODE'], how='left')
            df_merged['Allocate_Qty'] = df_merged['Allocate_Qty'].fillna(0)
            df_merged['Bal_Allocate_Qty'] = df_merged['RCV_QTY'] - df_merged['Allocate_Qty']
        else:
            df_merged = df_report
            df_merged['Allocate_Qty'] = 0
            df_merged['Bal_Allocate_Qty'] = df_merged['RCV_QTY']
            
        df_merged['Bal_Rcv_Qty'] = df_merged['PO_QTY'] - df_merged['RCV_QTY']
        
        merged_data = df_merged.to_dict(orient='records')
        
        previous_po = None
        for row in merged_data:
            current_po = row.get('PO_NO')
            row['SEPARATOR'] = current_po != previous_po
            previous_po = current_po
        
        print(merged_data)
                
        search_indices = list(range(10))
                
        context = {
            'base_rights' : request.base_rights,
            'main_buttons': True,
            'from_date': from_date,
            'to_date': to_date,
            'dropdown_po': dropdown_po,
            'report_data' : merged_data,
            'search_indices' : search_indices,
        }
        
        return render(request, 'reports/allocation_report.html', context)