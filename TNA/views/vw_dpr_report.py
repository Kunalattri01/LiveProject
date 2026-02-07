from django.views import View
from django.shortcuts import render, redirect
from django.db import connection, connections
from datetime import date, timedelta,datetime
from collections import defaultdict
from Database.models import *
from django.db.models import F

class DprReportView(View):
    def get(self, request):
        
        is_holiday = Holiday.objects.values('hoilday_date')
        holiday_dates_list = [row['hoilday_date'] for row in is_holiday]
        
        today = date.today() - timedelta(1)
        filter_date = today
        
        # Keep going back while it's a holiday or Sunday
        while filter_date in holiday_dates_list or filter_date.weekday() == 6:
            filter_date -= timedelta(days=1)
        
        # if today.weekday() == 0: # Monday
        #     filter_date = today - timedelta(2)
            
        # else:
        #     filter_date = today - timedelta(1)
        
        Planning_Unit = request.GET.get('unit_code') or ''
        Buyer_Code = request.GET.get('buyer_code') or ''
        
        
        dropdown_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",
            user_id = request.session.get('userid')).values(apps_buyer_code = F("buyer_code__app_buyer_code"),
                buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
                
        buyer_code_list = tuple(row['apps_buyer_code'] for row in dropdown_buyer)
        buyer_code_str = ', '.join(f"'{b}'" for b in buyer_code_list)
        
        dropdown_unit = GlobalPermissions.objects.filter(deleted = False, perm_type = "Unit", user_id = request.session.get('userid')).values("unit_code",unit_name=F('unit_code__unit_name')).order_by('unit_code__unit_name')
        unit_code_list = [row['unit_name'] for row in dropdown_unit]
        unit_code_str = ','.join([f"'{code}'" for code in unit_code_list])
        
        with connection.cursor() as cursor:
            
            sql_handover = f""" Select B.BUYER_NAME, P.Style_No, P.Order_No, P.Order_Date, MIN(P.File_Handover_Date) as Handover_Date, P.Planning_Unit, U.Unit_Name, trim(P.Buyer_Name) as Buyer_Code 
                                    from PPC_ALLOCATE P
                                    JOIN appsdata.dbo.order_st_mt O on P.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS = O.STYLE_NO 
                                            and P.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS = O.ORDER_NO and O.SHIPPED_STATUS = 'I'
                                    JOIN Unit U on P.Planning_Unit = U.Unit_Code
                                    JOIN Buyer_Mt B ON P.Buyer_Name = B.App_Buyer_Code
                                    where File_Handover_Date is not null and Planning_Unit <> '' AND
                                    (
                                        ('{Buyer_Code}' IS NOT NULL AND '{Buyer_Code}' <> '' AND P.Buyer_Name = '{Buyer_Code}')
                                        OR ('{Buyer_Code}' IS NULL OR '{Buyer_Code}' = '' AND P.Buyer_Name IN ({buyer_code_str}))
                                    )
                                    AND ('{Planning_Unit}' IS NULL OR P.Planning_Unit LIKE '%{Planning_Unit}%')
                                    Group by  P.Style_No, P.Order_No, P.Planning_Unit, U.Unit_Name, P.Buyer_Name, P.Order_Date, B.BUYER_NAME """
                                
            cursor.execute(sql_handover)
            handover_data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
            
        order_no = tuple(row['Order_No'] for row in handover_data)
        order_no_str = ', '.join(f"'{order}'" for order in order_no)
        
        with connections['ORACLE'].cursor() as cursor:
            
            if handover_data:
                
                sql_qty = f""" Select SUM(ADJ_QUANTITY) AS Order_Qty, ORDER_NO, STYLE_NO from ORDER_DT where ORDER_NO IN ({order_no_str}) GROUP BY ORDER_NO, STYLE_NO """
                cursor.execute(sql_qty)
                order_qty = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]

                sql_cutting = f""" SELECT TRIM(s.BUYER_CODE) as BUYER_CODE, S.STYLE_NO, S.ORDER_NO
                                ,(SELECT NVL(SUM(D.QTY),0) FROM ACTCUT_MT C JOIN ACTCUT_DT D ON C.ACTCUT_NO = D.ACTCUT_NO WHERE C.ORDER_NO=S.ORDER_NO AND TRUNC(c.ACTCUT_DATE)='{filter_date}') AS TODAY_QTY
                                ,NVL(SUM(D.QTY),0) TOTAL_TILL_QTY,'CUTTING' AS PROCESS
                                ,'' AS TYPE
                                ,U_ID ,'1' AS SNO 
                                FROM order_St_mt s 
                                left join ACTCUT_MT  C on C.ORDER_NO = s.order_no
                                left JOIN ACTCUT_DT D ON C.ACTCUT_NO = D.ACTCUT_NO

                                WHERE S.Order_No IN ({order_no_str}) --TRUNC(c.ACTCUT_DATE)>='01-JUL-25' AND c.ACTCUT_DATE<='31-JUL-25'
                                --AND C.STYLE_NO='800788KP HUG'
                                AND s.shipped_status='I'
                                GROUP BY S.STYLE_NO,S.ORDER_NO,U_ID, s.BUYER_CODE """
                cursor.execute(sql_cutting)
                cutting_data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                
                sql_2 = f""" SELECT TRIM(s.BUYER_CODE) as BUYER_CODE, S.STYLE_NO, S.ORDER_NO, SUM(p.TOTAL_QTY) AS TILL_DATE
                                ,(SELECT NVL(SUM(R.TOTAL_QTY),0) FROM PRODUCTION_RECEIPT_MT R WHERE R.RCV_DATE='{filter_date}' AND 
                                R.ORDER_NO = S.ORDER_NO AND P.RCV_TYPE='F' AND P.PROCESS = R.PROCESS) AS TODAY_RCV_QTY
                                ,p.process AS PROCESS
                                ,DECODE(RCV_TYPE,'F' ,'FRESH','R','REJECT','T','RETURN','A','ALTER') TYPE
                                ,u_id,'2' AS SNO 
                                FROM PRODUCTION_RECEIPT_MT  p 
                                join order_St_mt s on p.ORDER_NO = s.order_no and s.SHIPPED_STATUS = 'I'
                                WHERE S.Order_No IN ({order_no_str}) -- p.RCV_DATE>='01-JUL-25' 
                                AND p.RCV_TYPE='F' AND S.SHIPPED_STATUS='I' AND p.Process IN ('FABRICATION', 'STITCHING', 'PACKING')
                                GROUP BY s.BUYER_CODE,S.STYLE_NO,S.ORDER_NO,p.PROCESS,p.RCV_TYPE,p.U_ID """
                
                cursor.execute(sql_2)
                data_2 = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]

                
                sql_finishing = f""" SELECT TRIM(s.BUYER_CODE) as BUYER_CODE, S.STYLE_NO, S.ORDER_NO, SUM(f.TOTAL_QTY) AS TILL_DATE
                                    ,(SELECT SUM(R.TOTAL_QTY) FROM FINISHING_RECEIPT_MT R WHERE R.RCV_DATE = '{filter_date}' AND R.ORDER_NO=S.ORDER_NO AND R.RCV_TYPE='F') AS TODAY_RCV_QTY
                                    ,'FINISHING' as PROCESS
                                    ,DECODE(RCV_TYPE,'F' ,'FRESH','R','REJECT','T','RETURN','A','ALTER') TYPE
                                    ,u_id,'3' AS SNO 
                                    FROM FINISHING_RECEIPT_MT f
                                    join order_St_mt s on f.ORDER_NO = s.order_no and s.SHIPPED_STATUS = 'I'
                                    WHERE s.ORDER_NO IN ({order_no_str}) --- f.RCV_DATE>='01-JUL-25'
                                    GROUP BY s.BUYER_CODE, S.STYLE_NO, S.ORDER_NO, f.RCV_TYPE, f.U_ID """
                                    
                cursor.execute(sql_finishing)
                finishing_data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
            cursor.close()
            
        for row in handover_data:
            
            for qty in order_qty:
                if row['Style_No'] == qty['STYLE_NO'] and row['Order_No'] == qty['ORDER_NO']:
                    row['ORDER_QTY'] = qty['ORDER_QTY']
            
            for cut in cutting_data:
                if row['Style_No'] == cut['STYLE_NO'] and row['Order_No'] == cut['ORDER_NO'] and row['Buyer_Code'] == cut['BUYER_CODE']:
                    
                    row['TODAY_CUTTING'] = cut['TODAY_QTY']
                    row['TOTAL_CUTTING'] = cut['TOTAL_TILL_QTY']
                    # row['CUTTING'] = cut['PROCESS']
                    
                    
            for val in data_2:
                if row['Style_No'] == val['STYLE_NO'] and row['Order_No'] == val['ORDER_NO'] and row['Buyer_Code'] == val['BUYER_CODE']:
                    
                    row[f'TODAY_{val["PROCESS"]}'] = val['TODAY_RCV_QTY']
                    row[f'TOTAL_{val["PROCESS"]}'] = val['TILL_DATE']
                    # row['FABRICATION'] = val['PROCESS']
                    
                    
            for item in finishing_data:
                if row['Style_No'] == item['STYLE_NO'] and row['Order_No'] == item['ORDER_NO'] and row['Buyer_Code'] == item['BUYER_CODE']:
                    
                    row['TODAY_FINISHING'] = item['TODAY_RCV_QTY']
                    row['TOTAL_FINISHING'] = item['TILL_DATE']
                    row['FINISHING'] = item['PROCESS']
                    

        summary_brief = []
        
        for row in handover_data:
            is_exists = False
            if row['Unit_Name'] in unit_code_list:
                for val in summary_brief:
                    if row['Unit_Name'] == val['Unit_Name']:
                        is_exists = True
                        val['TOTAL_CUTTING'] += row.get('TOTAL_CUTTING') or 0
                        val['TODAY_CUTTING'] += row.get('TODAY_CUTTING') or 0
                        val['TODAY_FABRICATION'] += row.get('TODAY_FABRICATION') or 0
                        val['TOTAL_FABRICATION'] += row.get('TOTAL_FABRICATION') or 0
                        val['TOTAL_FINISHING'] += row.get('TOTAL_FINISHING') or 0
                        val['TODAY_FINISHING'] += row.get('TODAY_FINISHING') or 0
                        val['TOTAL_PACKING'] += row.get('TOTAL_PACKING') or 0
                        val['TODAY_PACKING'] += row.get('TODAY_PACKING') or 0
                        
                if not is_exists:
                    summary_brief.append({
                        'Unit_Name': row.get('Unit_Name'),
                        'TOTAL_CUTTING': row.get('TOTAL_CUTTING') or 0,
                        'TODAY_CUTTING': row.get('TODAY_CUTTING') or 0,
                        'TODAY_FABRICATION': row.get('TODAY_FABRICATION') or 0,
                        'TOTAL_FABRICATION': row.get('TOTAL_FABRICATION') or 0,
                        'TOTAL_FINISHING': row.get('TOTAL_FINISHING') or 0,
                        'TODAY_FINISHING': row.get('TODAY_FINISHING') or 0,
                        'TOTAL_PACKING': row.get('TOTAL_PACKING') or 0,
                        'TODAY_PACKING': row.get('TODAY_PACKING') or 0,
                    }) 
             
        detailed_data = defaultdict(lambda: defaultdict(list))
        
        for row in handover_data:
            
            unit_name = row['Unit_Name']
            buyer_name = row['BUYER_NAME']
            
            if row['Unit_Name'] in unit_code_list:
                
                detailed_data[unit_name][buyer_name].append({
                    'Style_No': row['Style_No'], 
                    'Order_No': row['Order_No'],
                    'ORDER_QTY': row['ORDER_QTY'],
                    'Order_Date': row['Order_Date'],
                    'TODAY_CUTTING': row.get('TODAY_CUTTING', 0),
                    'TOTAL_CUTTING': row.get('TOTAL_CUTTING', 0), 
                    'TODAY_FABRICATION': row.get('TODAY_FABRICATION', 0),
                    'TOTAL_FABRICATION': row.get('TOTAL_FABRICATION', 0),
                    'TOTAL_FINISHING': row.get('TOTAL_FINISHING',0),
                    'TODAY_FINISHING': row.get('TODAY_FINISHING',0),
                    'TOTAL_PACKING': row.get('TOTAL_PACKING',0),
                    'TODAY_PACKING': row.get('TODAY_PACKING',0), 
                })
        
        context = {
            'base_rights': request.base_rights,
            'main_buttons': True,
            'brief_data' : summary_brief,
            'detailed_data': dict(detailed_data),
            'dropdown_buyer': dropdown_buyer,
            'dropdown_unit': dropdown_unit,
        }
        
        return render(request, 'dpr_report.html', context)
    
    def post(self, request):
        return redirect('DprReportPage')