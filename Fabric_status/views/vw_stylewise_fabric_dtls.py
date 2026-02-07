from django.views import View
from django.shortcuts import render, redirect
from django.db import connection, connections
from datetime import datetime
from Database.models import *
from django.http import JsonResponse
from django.db.models import F

class StyleWiseFabDtlsView(View):
    def get(self,request):
        
        today = datetime.today()
        
        if today.month < 4:
            start_year = today.year - 1
        else:
            start_year = today.year

        from_date = request.GET.get('from_date') or datetime(start_year, 4, 1).date()
        to_date = request.GET.get('to_date') or datetime.now().date()
        buyer_code = request.GET.get('buyer_code') or ''
        vendor_code = request.GET.get('vendor_code') or ''
        
        buyer_code_list = buyer_code.split(',')
        buyer_code_str = ",".join([f"'{p}'" for p in buyer_code_list])
        
        vendor_code_list = vendor_code.split(',')
        vendor_code_str = ",".join([f"'{p}'" for p in vendor_code_list])
        
        print('buyer_code_str : ', buyer_code_str)
        print('vendor_code_str : ', vendor_code_str)
        
        dropdown_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",
            user_id = request.session.get('userid')).values(apps_buyer_code = F("buyer_code__app_buyer_code"),
                buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
        
        with connections["ORACLE"].cursor() as cursor:
            
            sql_vendor = f""" SELECT VENDOR_CODE, VENDOR_NAME FROM APVENDOR_MT where vendor_type in('F', 'J', 'R') ORDER BY 2 """
            cursor.execute(sql_vendor)
            dropdown_vendors = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
        

            sql_report = f""" Select b.buyer_name, PM.PO_NO, PM.PO_DATE, V.VENDOR_NAME,PD.STYLE_NO,PD.ORDER_NO
                                ,(select item_subgroup from item_mt where item_code=pd.item_code) as fab_group
                                ,PD.ITEM_CODE,PD.PRICE,PD.QUANTITY AS PO_QTY
                                ,NVL((SELECT SUM(QTY) FROM GREY_ISSUE_ORD_DT G,GREY_ISSUE_MT GM  WHERE G.STYLE_NO=PD.STYLE_NO AND G.ORDER_NO=PD.ORDER_NO AND G.ISSUE_NO=GM.ISSUE_NO 
                                AND G.ITEM_CODE=PD.RAW_ITEM AND G.PO_NO=PM.PO_NO AND GM.VENDOR_CODE=PM.VENDOR_CODE),0) AS GREIGE_ISSUE
                                ,NVL((SELECT SUM(QTY) FROM GREY_RETURN_ORD_DT D, GREY_RETURN_MT M WHERE M.RTN_NO=D.RTN_NO AND   D.PO_NO=PM.PO_NO AND D.ITEM_CODE=PD.RAW_ITEM  AND M.VENDOR_CODE=PM.VENDOR_CODE 
                                and d.style_no=pd.style_no and d.order_no=pd.order_no ),0) AS GREIGE_RETURN_QTY
                                ,NVL((SELECT SUM(QTY) FROM RCV_ORD_DT G,RECEIVE_MT GM  WHERE G.STYLE_NO=PD.STYLE_NO AND G.ORDER_NO=PD.ORDER_NO AND G.RCV_NO=GM.RCV_NO 
                                AND G.ITEM_CODE=PD.ITEM_CODE AND G.PO_NO=PM.PO_NO AND GM.VENDOR_CODE=PM.VENDOR_CODE and gm.reprocess='N'),0) AS RCV_QTY,
                                PD.QUANTITY - NVL((SELECT SUM(QTY) FROM RCV_ORD_DT G, RECEIVE_MT GM  WHERE G.STYLE_NO = PD.STYLE_NO AND G.ORDER_NO = PD.ORDER_NO AND G.RCV_NO = GM.RCV_NO AND G.ITEM_CODE = PD.ITEM_CODE AND G.PO_NO = PM.PO_NO AND GM.VENDOR_CODE = PM.VENDOR_CODE AND GM.REPROCESS = 'N'), 0) AS BAL_QTY,
                                PM.PO_TYPE,PM.IS_BULK,PM.PROCESS 
                                from po_mt pm
                                join po_dt pd on pm.po_no=pd.po_no
                                JOIN APVENDOR_MT V ON PM.VENDOR_CODE=V.VENDOR_CODE
                                left join order_st_mt s on pd.style_no=s.style_no and pd.order_no=s.order_no
                                left join  buyer_mt b on s.buyer_code=b.buyer_code
                                where 
                                    pm.po_date >= TO_DATE('{from_date}', 'YYYY-MM-DD') AND pm.po_date <= TO_DATE('{to_date}', 'YYYY-MM-DD')
                                    AND PM.PO_TYPE = 'P' AND IS_BULK IN('N') """

            if buyer_code:
                print('hjfdakjkjadfhkj', len(buyer_code_str))
                sql_report += f""" AND (s.buyer_code is null or s.buyer_code IN ({buyer_code_str})) """
            
            if vendor_code:
                sql_report += f""" AND (PM.VENDOR_CODE is null or PM.VENDOR_CODE IN ({vendor_code_str})) """
                
            sql_report += f"""  order by 
                                    v.vendor_name """
                                
            cursor.execute(sql_report)
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            # print('report_data : ', sql_report)
            print('report_data : ', report_data)
        
        
        search_indices = list(range(16))
        
        context = {
            'main_buttons': True,
            'base_rights' : request.base_rights,
            'from_date': from_date,
            'to_date': to_date,
            'dropdown_vendors': dropdown_vendors,
            'report_data': report_data,
            'search_indices': search_indices,
            'dropdown_buyer': dropdown_buyer,
        }
        return render(request,'stylewise_fabric_dtls.html',context)
    
    
    def post(self,request):
        return redirect('StyleWiseFabDtlsPage')