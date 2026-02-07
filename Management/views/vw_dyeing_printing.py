from django.views import View
from django.shortcuts import render , redirect
import datetime 
from django.db import connections
from decimal import Decimal
import json

class DyeingPrintingView(View):
    def get(self,request):
        
        from_date =  request.GET.get('from_date') or datetime.datetime.now().date() - datetime.timedelta(30)
        to_date =  request.GET.get('to_date') or datetime.datetime.now().date() 
        process = request.GET.get('process') or ''
        
        # ============================ [ ORACLE ] ==============================================
        
        with connections['ORACLE'].cursor() as cursor:
                   
            sql_dropdown = f""" select distinct pm.process from PO_MT pm  where  PM.PROCESS IN ('EMBROIDERY','DYEING','COMP EMB','PRINTING') ORDER BY pm.process ASC"""
            cursor.execute(sql_dropdown)
            dropdown_process = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
    
            sql_charts = f""" select 
                                substr(V.VENDOR_NAME,1,15) VENDOR_NAME,PM.PROCESS,SUM(PD.QUANTITY) BOOKED_QTY,SUM(PD.AMOUNT) AS TOTAL_AMOUNT 
                                from po_mt PM
                                JOIN PO_DT PD ON PM.PO_NO=PD.PO_NO
                                JOIN ITEM_MT I ON PD.ITEM_CODE=I.ITEM_CODE
                                JOIN APVENDOR_MT V ON PM.VENDOR_CODE=V.VENDOR_CODE
                                WHERE PD.ITEM_CODE IN (SELECT ITEM_CODE FROM ITEM_MT WHERE ITEM_GROUP='FABRIC' )
                                AND PM.PO_TYPE='P' AND (pm.bulk_po_type IS NULL OR PM.BULK_PO_TYPE='B')
                                AND (PM.PROCESS = '{process}' or '{process}' is null)
                                AND PM.PO_DATE>='{from_date}' AND PM.PO_DATE<='{to_date}'
                                GROUP BY 
                                PM.PROCESS,V.VENDOR_NAME """
                                
            cursor.execute(sql_charts)
            charts_data = cursor.fetchall()
            
            # Extracting data into lists
            vendor = [fields[0] for fields in charts_data]
            process = [fields[1] for fields in charts_data]
            booked_qty = [float(fields[2]) if isinstance(fields[2], Decimal) else fields[2] for fields in charts_data]
            total_amt = [float(fields[3]) if isinstance(fields[3], Decimal) else fields[3] for fields in charts_data]
            
            cursor.close()
                         
        # ================================ [ Default Data ] =======================================
        
        context = {
            "base_rights":request.base_rights,
            "main_buttons":True,
            "dropdown_process":dropdown_process,
            "from_date":from_date,
            "to_date":to_date,
            "vendor":json.dumps(vendor),
            "Process":json.dumps(process),
            "Booked_qty":booked_qty,
            "total_amt":total_amt,
        }
        
        return render(request,"dyeing_printing.html",context)
    
    def post(self,request):
        return redirect("DyeingPrintingPage")