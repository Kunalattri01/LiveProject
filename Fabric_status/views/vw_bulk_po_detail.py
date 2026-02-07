from django.views import View
from django.shortcuts import render, redirect
from django.db import connections
import datetime
import json


class BulkPoDetailView(View):

    def get(self, request):
        
        from_date = request.GET.get("from_date") or  datetime.datetime.now().date()
        to_date = request.GET.get("to_date") or datetime.datetime.now().date()
        vendor_code = request.GET.get("vendor") or ''
        item_code = request.GET.get("item_code") or ''
        print('item_code',item_code)

        with connections["ORACLE"].cursor() as cursor:  
            
            sql_vendor = f"""SELECT VENDOR_CODE,VENDOR_NAME FROM APVENDOR_MT  where vendor_type in('F','J') ORDER BY 2 """
            cursor.execute(sql_vendor)
            dropdown_vendors = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            sql_item_code = f""" SELECT DISTINCT ITEM_SUBGROUP FROM ITEM_MT WHERE ITEM_GROUP='FABRIC' ORDER BY ITEM_SUBGROUP """
            cursor.execute(sql_item_code)
            dropdown_item_code = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            sql = f""" select b.buyer_name,PM.PO_NO,PM.PO_DATE,V.VENDOR_NAME,PD.STYLE_NO,PD.ORDER_NO,PD.ITEM_CODE,PD.PRICE,PD.  QUANTITY AS PO_QTY
                ,NVL((SELECT SUM(QTY) FROM GREY_ISSUE_DT G,GREY_ISSUE_MT GM  WHERE  G.ISSUE_NO=GM.ISSUE_NO 
                AND G.ITEM_CODE=PD.RAW_ITEM AND G.PO_NO=PM.PO_NO AND GM.VENDOR_CODE=PM.VENDOR_CODE),0) AS GREIGE_ISSUE
                ,NVL((SELECT SUM(QTY) FROM GREY_RETURN_DT D, GREY_RETURN_MT M WHERE M.RTN_NO=D.RTN_NO AND   D.PO_NO=PM.PO_NO AND D.ITEM_CODE=PD.RAW_ITEM  AND M.VENDOR_CODE=PM.VENDOR_CODE),0) AS GREIGE_RETURN_QTY
                ,NVL((SELECT (NVL(SUM(D.QTY_RET_OK),0)+ NVL(SUM(D.QTY_RET_REJECT),0))  FROM RETURN_DT D, RETURN_MT M WHERE M.RTN_NO=D.RTN_NO AND   D.PO_NO=PM.PO_NO 
                AND (
                D.ITEM_CODE = CASE  WHEN PM.PO_TYPE = 'G' THEN PD.ITEM_CODE   ELSE PD.RAW_ITEM  END )  AND M.VENDOR_CODE=PM.VENDOR_CODE),0) AS RETURN_QTY
                ,NVL((SELECT SUM(QTY) FROM RECEIVE_DT G,RECEIVE_MT GM  WHERE  G.RCV_NO=GM.RCV_NO 
                AND G.ITEM_CODE=PD.ITEM_CODE AND G.PO_NO=PM.PO_NO AND GM.VENDOR_CODE=PM.VENDOR_CODE and gm.reprocess='N'),0) AS RCV_QTY
                ,PM.PO_TYPE
                ,DECODE(PM.PO_TYPE,'P','PROCESS','G','GREIGE_READY') AS TYPE
                ,PM.IS_BULK,PM.PROCESS 
                from po_mt pm
                join po_dt pd on pm.po_no=pd.po_no
                JOIN APVENDOR_MT V ON PM.VENDOR_CODE=V.VENDOR_CODE
                left join order_st_mt s on pd.style_no=s.style_no and pd.order_no=s.order_no
                left join  buyer_mt b on s.buyer_code=b.buyer_code
                where 
                pm.po_date>='{from_date}' AND pm.po_date<='{to_date}'
                ----AND PM.PO_TYPE='G' 
                AND IS_BULK IN('Y') 
                ---AND PM.VENDOR_CODE in('{vendor_code}') 
                AND (PM.VENDOR_CODE = '{vendor_code}' OR '{vendor_code}' IS NULL)
                AND PD.ITEM_CODE IN(SELECT ITEM_CODE FROM ITEM_MT WHERE ITEM_SUBGROUP='{item_code}' OR '{item_code}' IS NULL) 
                order by v.vendor_name,pm.po_no---,pm.process """
                
                # SELECT DISTINCT ITEM_SUBGROUP FROM ITEM_MT WHERE ITEM_GROUP='FABRIC' ORER BY ITEM_SUBGROUP
        
            cursor.execute(sql)
            data = [ {cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            search_indices = list(range(14))
            context = {
                "main_buttons": True,
                "from_date": from_date,
                "to_date": to_date,
                "vendor_code": vendor_code,
                'base_rights' : request.base_rights,
                "dropdown_vendors": dropdown_vendors,
                "data": data,
                "search_indices": search_indices,
                "dropdown_item_code": dropdown_item_code,
            }

            # print(data) 
            cursor.close()

        return render(request, "BulkPoDetail.html", context)
