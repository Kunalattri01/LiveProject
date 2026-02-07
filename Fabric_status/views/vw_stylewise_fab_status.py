from django.views import View
from django.shortcuts import render, redirect
from django.db import connections
import datetime
from Database.models import *
from django.http import JsonResponse

class StyleWiseFabricStatusView(View):
    def get(self,request):
        
        from_date =  request.GET.get('from_date') or datetime.datetime.now().date() - datetime.timedelta(90)
        to_date =  request.GET.get('to_date') or datetime.datetime.now().date() 
        item_code = request.GET.get("item_code") or ''
        buyer_code = request.GET.get("buyer_code") or ''
        shipped_status = request.GET.get("shipped_status") 
        
        rights_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code__app_buyer_code")
        rights_buyer = tuple([row['buyer_code__app_buyer_code'] for row in rights_buyer])
        rights_buyer_str = ",".join([f"'{buyer}'" for buyer in rights_buyer])
        
        with connections["ORACLE"].cursor() as cursor: 
            
            oracle_ItemCode = f""" SELECT DISTINCT ITEM_SUBGROUP FROM ITEM_MT WHERE ITEM_GROUP='FABRIC' ORDER BY ITEM_SUBGROUP """
            cursor.execute(oracle_ItemCode)
            dropdown_ItemCode = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # sql_buyers = f"""SELECT DISTINCT BUYER_NAME, BUYER_CODE FROM BUYER_MT where buyer_name <>'DUMMY' ORDER BY  BUYER_NAME"""
            sql_buyers = f""" SELECT DISTINCT BUYER_NAME, TRIM(BUYER_CODE) AS BUYER_CODE FROM BUYER_MT where buyer_name <>'DUMMY' AND TRIM(BUYER_CODE) IN ({rights_buyer_str}) ORDER BY  BUYER_NAME """
            cursor.execute(sql_buyers)
            dropdown_buyers = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            oracle_report = f""" select DISTINCT S.SAVE_DATE,
                                    (SELECT MERCHANDISER FROM ORDER_MT WHERE ORDER_NO=A.ORDER_NO) AS MERCHANT
                                    ,A.STYLE_NO,A.ORDER_NO
                                    ,(select item_subgroup from item_mt where item_code=a.process_item) as fab_group
                                    ,A.process_item as ITEM_CODE,A.order_color,A.patt_avg AVERAGE, A.CUT_EXCESS
                                    ,(SELECT SUM(ADJ_QUANTITY) FROM ORDER_DT WHERE STYLE_NO=A.STYLE_NO AND ORDER_NO=A.ORDER_NO AND COLOR_COMBO=A.ORDER_COLOR) AS NO_OF_PCS
                                    ,(A.patt_avg * (SELECT SUM(ADJ_QUANTITY) FROM ORDER_DT WHERE STYLE_NO=A.STYLE_NO AND ORDER_NO=A.ORDER_NO AND COLOR_COMBO=A.ORDER_COLOR))
                                     + ((A.patt_avg * (SELECT SUM(ADJ_QUANTITY) FROM ORDER_DT WHERE STYLE_NO=A.STYLE_NO AND ORDER_NO=A.ORDER_NO AND COLOR_COMBO=A.ORDER_COLOR))* A.CUT_EXCESS/100) AS REQ_QTY
                                    ,(SELECT NVL(SUM(QUANTITY),0) FROM PO_DT  WHERE  STYLE_NO=A.STYLE_NO AND ORDER_NO=A.ORDER_NO AND ITEM_CODE=A.PROCESS_ITEM) AS PO_QTY
                                    ,(( select nvl(SUM(RD.QTY),0)  from RECEIVE_MT R JOIN RCV_ORD_DT RD ON R.RCV_NO=RD.RCV_NO   where RD.ORDER_NO =A.ORDER_NO and trim(RD.ITEM_CODE) =trim(A.PROCESS_ITEM))
                                    -
                                    (select NVL(SUM(RD.OK_QTY),0) + NVL(SUM(RD.REJ_QTY),0) + NVL(SUM(RD.DISP_QTY),0)  from RETURN_ORD_DT RD  JOIN RETURN_MT RM ON RD.RTN_NO = RM.RTN_NO  
                                    where  RD.ORDER_NO =A.ORDER_NO   and rd.item_code=A.PROCESS_ITEM)) as RECEIVE_QTY
                                    ,( SELECT NVL(SUM(FD.QTY),0)  FROM FAB_CUT_ISSUE_DT FD WHERE ORDER_NO=A.ORDER_NO AND ITEM_CODE=A.PROCESS_ITEM) AS PROD_ISSUE_QTY
                                    ,(select WM_CONCAT(DISTINCT m.po_no||' ' || ' ' ||v.vendor_name || '(  ' || M.PROCESS || ')  ' ) from po_mt m , po_dt d,apvendor_mt v  ,ITEM_MT I
                                    where m.vendor_code=v.vendor_code and m.po_no=d.po_no and  d.STYLE_NO=A.STYLE_NO AND d.ORDER_NO=A.ORDER_NO AND D.ITEM_CODE=I.ITEM_CODE AND I.ITEM_GROUP='FABRIC' )  as all_po_no
                                    ,S.REMARKS1,
                                    (select WM_CONCAT(DISTINCT m.po_no||' ' || ' ' ||SUBSTR(v.vendor_name, 1, 5) || '(  ' || M.PROCESS || ')  ' ) from po_mt m , po_dt d,apvendor_mt v  ,ITEM_MT I
                                    --- ,(select WM_CONCAT(DISTINCT m.po_no||'' || '' ||'' || '' ) from po_mt m , po_dt d,apvendor_mt v  ,ITEM_MT I
                                    where m.vendor_code=v.vendor_code and m.po_no=d.po_no and  d.STYLE_NO=A.STYLE_NO AND d.ORDER_NO=A.ORDER_NO AND D.ITEM_CODE=I.ITEM_CODE AND I.ITEM_GROUP='FABRIC' and d.ITEM_CODE = A.PROCESS_ITEM )  as po_no
                                    from  MERCH_ORDER_FABRIC_AVG_DT A 
                                    JOIN ORDER_ST_MT S ON S.SHIPPED_STATUS = '{shipped_status}' AND A.STYLE_NO=S.STYLE_NO AND A.ORDER_NO=S.ORDER_NO AND TRIM(S.BUYER_CODE) IN ('{buyer_code}') and S.order_date between '{from_date}' AND '{to_date}'
                                    Where A.order_no LIKE '%ISH/F-38%'
                                    ---AND A.PROCESS_ITEM IN(SELECT ITEM_CODE FROM ITEM_MT WHERE (ITEM_SUBGROUP IN('{item_code}') or '{item_code}' IS NULL)) )
                                    AND (
                                        '{item_code}' IS NULL OR '{item_code}' = '' OR A.PROCESS_ITEM IN (
                                            SELECT ITEM_CODE FROM ITEM_MT WHERE ITEM_SUBGROUP IN ('{item_code}')
                                        )
                                    )
                                    ORDER  BY   
                                    To_NUMBER(REGEXP_SUBSTR(A.ORDER_NO, '[0-9]+$', 1, 1)),A.ORDER_NO
                                    """
                                    
            cursor.execute(oracle_report)
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            for row in report_data:
                
                row['Rcv_Perc'] = ((row.get('RECEIVE_QTY') / row.get('PO_QTY')) * 100) if row.get('RECEIVE_QTY') else 0
                row['Balance_Qty'] = row.get('REQ_QTY') - row.get('PROD_ISSUE_QTY') if row.get('PROD_ISSUE_QTY') else row.get('REQ_QTY')
                
                
            if call := request.GET.get('call'):
                if call == 'get_issue':
                    order_no = request.GET.get('order_no')
                    item_code = request.GET.get('item_code')
                    
                    if order_no and item_code:
                        sql_1 = """   SELECT TO_CHAR(FM.ISSUE_DATE, 'DD-Mon-YY') AS ISSUE_DATE, FM.FAB_ISSUE_NO, 
                                        FM.VENDOR_CODE, V.VENDOR_NAME, NVL(SUM(FD.QTY),0) as ISSUE_QTY 
                                        FROM FAB_CUT_ISSUE_DT FD 
                                        JOIN FAB_CUT_ISSUE_MT FM ON FD.FAB_ISSUE_NO=FM.FAB_ISSUE_NO 
                                        JOIN APVENDOR_MT V ON FM.VENDOR_CODE=V.VENDOR_CODE
                                            WHERE ORDER_NO = %s AND ITEM_CODE = %s
                                        GROUP BY 
                                            FM.ISSUE_DATE, FM.FAB_ISSUE_NO, FM.VENDOR_CODE, V.VENDOR_NAME """
                                            
                        cursor.execute(sql_1, (order_no, item_code))
                        issue_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(issue_data, safe=False)
                    
        search_indices = list(range(20))
        
        context = {
            'main_buttons': True,
            'base_rights' : request.base_rights,
            'from_date': from_date,
            'to_date': to_date,
            'report_data': report_data,
            'search_indices': search_indices,
            'dropdown_ItemCode': dropdown_ItemCode,
            'dropdown_buyers': dropdown_buyers,
        }
        return render(request,'stylewise_fab_status.html',context)
    
    def post(self,request):
        return redirect('Stylewise_Fab_Status_Page')