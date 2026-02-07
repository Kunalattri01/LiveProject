from django.views import View
from django.shortcuts import render, redirect
from django.db import connections, connection
import datetime
from Database.models import *
from io import BytesIO
from django.core.cache import cache
import pandas as pd
from django.http import JsonResponse, HttpResponse
from UserInterface.utility import Get_Excel
from collections import defaultdict
from django.contrib import messages

class TestView(View):
    def get(self, request):
        
        # ------------------------------------[ Ajax to download excel ] -----------------------------
        if request.GET.get('call') == 'get_excel':
            excel_content = cache.get('fabric_excel_file')
            if not excel_content:
                return JsonResponse({'error': 'Excel not ready or cache expired. Please reload the page.'}, status=400)

            response = HttpResponse(
                excel_content,
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = 'attachment; filename="Special_Report.xlsx"'
            return response
        
        
        from_date =  request.GET.get('from_date') or datetime.datetime.now().date() - datetime.timedelta(90)
        to_date =  request.GET.get('to_date') or datetime.datetime.now().date() 
        buyer_code = request.GET.get("buyer_code") or ''
        shipped_status = request.GET.get("shipped_status")
        
        item_code = request.GET.get("item_code") or ''
        item_code_list = item_code.split(',')
        
        special_mappings = {
            "20S SHEETING": "20,S SHEETING",
            "30S SHEETING": "30,S SHEETING",
            "60S CAMBRIC": "60,S CAMBRIC",
            "60S MODAL DOBBY MD-1": "60,S MODAL DOBBY MD-1",
        }
  
        # Normalize / map special cases
        normalized_list = []

        for item in item_code_list:
            item_clean = item.strip()
            # Replace known alias with correct value
            corrected = special_mappings.get(item_clean, item_clean)
            normalized_list.append(corrected)
        
        # Build SQL string
        item_code_str = ",".join([f"'{p}'" for p in normalized_list]) 
        
        rights_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code__app_buyer_code")
        rights_buyer = tuple([row['buyer_code__app_buyer_code'] for row in rights_buyer])
        rights_buyer_str = ",".join([f"'{buyer}'" for buyer in rights_buyer])
        
        with connections["ORACLE"].cursor() as cursor: 
            
            oracle_ItemCode = f""" SELECT DISTINCT REPLACE(ITEM_SUBGROUP, ',', '') as ITEM_SUBGROUP FROM ITEM_MT WHERE ITEM_GROUP='FABRIC' ORDER BY ITEM_SUBGROUP """
            cursor.execute(oracle_ItemCode)
            dropdown_ItemCode = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            sql_buyers = f""" SELECT DISTINCT BUYER_NAME, TRIM(BUYER_CODE) AS BUYER_CODE FROM BUYER_MT where buyer_name <>'DUMMY' AND TRIM(BUYER_CODE) IN ({rights_buyer_str}) ORDER BY  BUYER_NAME """
            cursor.execute(sql_buyers)
            dropdown_buyers = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            oracle_report = f""" select DISTINCT S.SAVE_DATE, B.BUYER_NAME, TO_DATE(S.DELIVERY_DATE) AS DELIVERY_DATE,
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
                                    ,(select WM_CONCAT(DISTINCT m.po_no||' ' || ' ' ||SUBSTR(v.vendor_name, 1, 5) || '(  ' || M.PROCESS || ')  ' ) from po_mt m , po_dt d,apvendor_mt v  ,ITEM_MT I
                                    --- ,(select WM_CONCAT(DISTINCT m.po_no||'' || '' ||'' || '' ) from po_mt m , po_dt d,apvendor_mt v  ,ITEM_MT I
                                    where m.vendor_code=v.vendor_code and m.po_no=d.po_no and  d.STYLE_NO=A.STYLE_NO AND d.ORDER_NO=A.ORDER_NO AND D.ITEM_CODE=I.ITEM_CODE AND I.ITEM_GROUP='FABRIC' and d.ITEM_CODE = A.PROCESS_ITEM )  as po_no
                                    ,S.REMARKS1
                                    from  MERCH_ORDER_FABRIC_AVG_DT A 
                                    JOIN ORDER_ST_MT S ON S.SHIPPED_STATUS = '{shipped_status}' AND A.STYLE_NO=S.STYLE_NO AND A.ORDER_NO=S.ORDER_NO AND TRIM(S.BUYER_CODE) IN ('{buyer_code}') and S.order_date between '{from_date}' AND '{to_date}'
                                    JOIN BUYER_MT B ON S.BUYER_CODE = B.BUYER_CODE
                                    Where A.order_no LIKE '%ISH/F-38%'
                                    
                                    ---AND A.PROCESS_ITEM IN(SELECT ITEM_CODE FROM ITEM_MT WHERE (ITEM_SUBGROUP IN('{item_code}') or '{item_code}' IS NULL)) )
                                    AND (
                                        '{item_code}' IS NULL OR '{item_code}' = '' OR A.PROCESS_ITEM IN (
                                            SELECT ITEM_CODE FROM ITEM_MT WHERE ITEM_SUBGROUP IN ({item_code_str})
                                        )
                                    )
                                    ORDER  BY   
                                        DELIVERY_DATE ASC
                                    --- To_NUMBER(REGEXP_SUBSTR(A.ORDER_NO, '[0-9]+$', 1, 1)),A.ORDER_NO
                                    """
                                    
            cursor.execute(oracle_report)
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            order_no_list = [row['ORDER_NO']  for row in report_data]
            order_no_str = ', '.join(f"'{o}'" for o in order_no_list)
            
        with connection.cursor() as cursor:
            if report_data:
                sql_saved = f""" Select STYLE_NO, ORDER_NO, ITEM_CODE, Color AS ORDER_COLOR, Prod_Start_Date, Ex_Factory_Date, Greige_Start_Date, Greige_End_Date, FOB_Rcv_Date, Process_Start_Date, Process_End_Date, Remarks as Saved_Remarks
                                    from STYLE_STATUS_MT
                                    Where 
                                        Order_No IN ({order_no_str}) 
                                    ORDER BY 
                                       Ex_Factory_Date ASC  """
                                    
                cursor.execute(sql_saved)
                saved_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

        if report_data:
            
            df_report = pd.DataFrame(report_data)
            
            if saved_data :
                df_saved = pd.DataFrame(saved_data)
                
                df_report = df_report.merge(df_saved, on=['STYLE_NO', 'ORDER_NO', 'ITEM_CODE', 'ORDER_COLOR'], how='left')
                df_report['DELIVERY_DATE'] = df_report['Ex_Factory_Date'].combine_first(df_report['DELIVERY_DATE'])
                
            df_report.sort_values(by='DELIVERY_DATE', ascending=True, inplace=True)
            report_data = df_report.to_dict(orient='records')
            
        for row in report_data:
            
                # row['Rcv_Perc'] = ((row.get('RECEIVE_QTY') / row.get('PO_QTY')) * 100) if row.get('RECEIVE_QTY') else 0
                row['Balance_Qty'] = row.get('REQ_QTY') - row.get('RECEIVE_QTY') if row.get('RECEIVE_QTY') else row.get('REQ_QTY')
                
                
        # ------------------------------------ [ Prepare Excel to download ] ---------------------\
        if report_data:
            
            grouped_data = defaultdict(list)
            for row in report_data:
                grouped_data[row['FAB_GROUP']].append(row)

            # Generate Excel and cache the binary content
            try:
                excel_buffer = Get_Excel(grouped_data)
                excel_buffer.seek(0)
                cache.set('fabric_excel_file', excel_buffer.read(), timeout=600)
            except Exception as e:
                return JsonResponse({'error': f"Error generating Excel: {str(e)}"})

       
        search_indices = list(range(21))
        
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
        return render(request,'style_fab_status_excel.html',context)
    
    def post(self,request):
        
        entry_by = request.session.get('userid')
        entry_on = datetime.datetime.now()
        
        row_count = request.POST.get('row_count')
        buyer_code = request.GET.get('buyer_code')
        
        saved_flag = False
        
        with connection.cursor() as cursor:
            
            for i in range(int(row_count)):
                
                style_no = request.POST.get(f'style_no_{i + 1}')
                order_no = request.POST.get(f'order_no_{i + 1}')
                item_code = request.POST.get(f'item_code_{i + 1}')
                color = request.POST.get(f'color_{i + 1}')
                prod_start = request.POST.get(f'prod_start_{i + 1}') or None
                x_factory = request.POST.get(f'x_factory_{i + 1}') or None
                greige_start = request.POST.get(f'greige_start_{i + 1}') or None
                greige_end = request.POST.get(f'greige_end_{i + 1}') or None
                fob_rcv = request.POST.get(f'fob_rcv_{i + 1}') or None
                process_start = request.POST.get(f'process_start_{i + 1}') or None
                process_end = request.POST.get(f'process_end_{i + 1}') or None
                remarks = request.POST.get(f'cmts_{i + 1}')
                
                if (
                    (buyer_code and style_no and order_no and color and item_code) 
                        and 
                    (prod_start or x_factory or greige_start or greige_end or fob_rcv or process_start or process_end or remarks)
                ):
                    
                    sql_upsert = """ IF NOT EXISTS (
                                            SELECT 1 FROM STYLE_STATUS_MT 
                                            WHERE 
                                                BUYER_CODE = %s AND STYLE_NO = %s AND ORDER_NO = %s AND ITEM_CODE = %s AND COLOR = %s
                                        )
                                        BEGIN
                                            INSERT INTO STYLE_STATUS_MT 
                                                (Buyer_Code, Style_No, Order_No, Item_Code, Color, Prod_Start_Date, Ex_Factory_Date, Greige_Start_Date, Greige_End_Date, FOB_Rcv_Date, Process_Start_Date, Process_End_Date, Remarks, Entry_by, Entry_On)
                                            VALUES 
                                                (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                                        END
                                        ELSE
                                        BEGIN
                                            UPDATE STYLE_STATUS_MT 
                                            SET 
                                                Prod_Start_Date = %s, Ex_Factory_Date = %s, Greige_Start_Date = %s, Greige_End_Date = %s, FOB_Rcv_Date = %s, Process_Start_Date = %s, Process_End_Date = %s, Remarks = %s
                                            WHERE 
                                                Buyer_Code = %s AND Style_No = %s AND Order_No = %s AND Item_Code = %s AND Color = %s
                                        END """

                    # cursor.execute(sql_upsert, (buyer_code, style_no, order_no, item_code, color,
                    #                             buyer_code, style_no, order_no, item_code, color, prod_start, x_factory, greige_start, greige_end, fob_rcv, process_start, process_end, remarks, entry_by, entry_on,
                    #                             prod_start, x_factory, greige_start, greige_end, fob_rcv, process_start, process_end, remarks,
                    #                             buyer_code, style_no, order_no, item_code, color))
                    
                    cursor.execute(sql_upsert, (
                        # 1. For IF NOT EXISTS clause
                        buyer_code, style_no, order_no, item_code, color,
                        
                        # 2. For INSERT clause
                        buyer_code, style_no, order_no, item_code, color,
                        prod_start, x_factory, greige_start, greige_end,
                        fob_rcv, process_start, process_end,
                        remarks, entry_by, entry_on,
                        
                        # 3. For UPDATE clause
                        prod_start, x_factory, greige_start, greige_end,
                        fob_rcv, process_start, process_end, remarks,
                        
                        # 4. WHERE clause for UPDATE
                        buyer_code, style_no, order_no, item_code, color
                    ))

                    saved_flag = True
                    
        if saved_flag :
            messages.success(request, 'Data Has been saved successfully')
        # return redirect('StyleStatusExcel')
        return redirect(request.get_full_path())