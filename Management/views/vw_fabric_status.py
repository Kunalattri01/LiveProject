from django.views import View
from django.shortcuts import render , redirect
from django.db import connections
import datetime

class FabricStatusView(View):
    def get(self,request):
        
        from_date =  request.GET.get('from_date') or datetime.datetime.now().date() - datetime.timedelta(30)
        to_date =  request.GET.get('to_date') or datetime.datetime.now().date() 
        vendor = request.GET.get('vendor')
        item_subgrp = request.GET.get('sub_group')
        search_indices =list(range(13))
        # print('vendor',vendor)
        # print('item_subgrp',item_subgrp)
        
        with connections['ORACLE'].cursor() as cursor:
            
            sql_dropdown1 = f"""SELECT VENDOR_CODE,VENDOR_NAME FROM APVENDOR_MT  where vendor_type in('F','J') ORDER BY 2 """
            cursor.execute(sql_dropdown1)
            dropdown_vendor = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            sql_dropdown2 = f"""select DISTINCT item_subgroup from item_mt where ITEM_GROUP='FABRIC' ORDER BY 1"""
            cursor.execute(sql_dropdown2)
            dropdown_itemgrp = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            # print(dropdown_itemgrp)
            
            sql = f"""select b.buyer_name,PM.PO_NO,PM.PO_DATE,V.VENDOR_NAME,PD.STYLE_NO,PD.ORDER_NO,PD.ITEM_CODE,PD.PRICE,PD.QUANTITY AS PO_QTY
                        ,NVL((SELECT SUM(QTY) FROM GREY_ISSUE_ORD_DT G,GREY_ISSUE_MT GM  WHERE G.STYLE_NO=PD.STYLE_NO AND G.ORDER_NO=PD.ORDER_NO AND G.ISSUE_NO=GM.ISSUE_NO 
                        AND G.ITEM_CODE=PD.RAW_ITEM AND G.PO_NO=PM.PO_NO AND GM.VENDOR_CODE=PM.VENDOR_CODE),0) AS GREIGE_ISSUE
                        ,NVL((SELECT SUM(QTY) FROM RCV_ORD_DT G,RECEIVE_MT GM  WHERE G.STYLE_NO=PD.STYLE_NO AND G.ORDER_NO=PD.ORDER_NO AND G.RCV_NO=GM.RCV_NO 
                        AND G.ITEM_CODE=PD.ITEM_CODE AND G.PO_NO=PM.PO_NO AND GM.VENDOR_CODE=PM.VENDOR_CODE and gm.reprocess='N'),0) AS RCV_QTY
                        ,PM.PO_TYPE,PM.IS_BULK,PM.PROCESS 
                        from po_mt pm
                        join po_dt pd on pm.po_no=pd.po_no
                        JOIN APVENDOR_MT V ON PM.VENDOR_CODE=V.VENDOR_CODE
                        left join order_st_mt s on pd.style_no=s.style_no and pd.order_no=s.order_no
                        left join  buyer_mt b on s.buyer_code=b.buyer_code
                        where 
                        pm.po_date>='{from_date}' AND pm.po_date<='{to_date}'
                        AND PM.PO_TYPE='P' AND IS_BULK='N'
                        AND (
                            '{vendor}' IS NULL OR PM.VENDOR_CODE = '{vendor}' 
                        )
                        AND (
                            '{item_subgrp}' IS NULL OR PD.ITEM_CODE IN (SELECT ITEM_CODE 
                                                                        FROM ITEM_MT 
                                                                        WHERE ITEM_SUBGROUP = '{item_subgrp}' 
                                                   AND IS_RAW = 'P')
                        )
                        order by v.vendor_name,pm.process"""
            cursor.execute(sql)
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
            # print(report_data)
        context = {
            "main_buttons":True,     
            'base_rights': request.base_rights,
            'from_date': from_date,
            'to_date': to_date,
            'report_data': report_data,
            'search_indices': search_indices,
            'dropdown_vendor': dropdown_vendor,
            'dropdown_itemgrp': dropdown_itemgrp,
        }
        return render(request,'fabric_status.html',context)

    def post(self,request):
        
        return redirect('FabricStatusPage')