from django.views import View
from django.shortcuts import render , redirect
from django.db import connections
from Database.models import *
from django.db.models import F
import datetime 
import json

class OrderDeliveryView(View):
    def get(self,request):
        
        from_date =  request.GET.get('from_date') or datetime.datetime.now().date() - datetime.timedelta(30)
        to_date =  request.GET.get('to_date') or datetime.datetime.now().date()
        buyer_code = request.GET.get('buyer') 
        search_indices = list(range(18))
        
        dropdown_buyers = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",
            user_id = request.session.get('userid')).values(apps_buyer_code = F("buyer_code__app_buyer_code"),
                buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
        
        
        with connections['ORACLE'].cursor() as cursor:
        
            # ============================================= [ Report Data ] ===================================
            sql_report = f"""
                            SELECT B.BUYER_NAME,TRIM(MT.BUYER_CODE) AS BUYER_CODE,MT.BUYER_STYLE,MT.BUYER_ORDER ,MT.STYLE_NO, MT.ORDER_NO, 
                            (SELECT STYLE_GROUP FROM STYLE_MT WHERE STYLE_NO=MT.STYLE_NO) STYLE_TYPE , 
                            TO_DATE(MT.DELIVERY_DATE,'YYYY-MM-DD HH24:MI:SS') DELIVERY_DATE
                            ,MIN(DT.SHIP_DATE ) ACTUAL_DELV
                            ,DT.PO_BO_NO,
                            DT.SHIP_DATE,
                            MT.SHIPPED_STATUS,
                            TO_CHAR(SHIP_DATE, 'MON-YY') AS formatted_date
                            ,OMT.MERCHANDISER, MT.DUE_SEASON, MT.DUE_YEAR 
                            ,TO_DATE(MT.ORDER_DATE,'YYYY-MM-DD HH24:MI:SS') ORDER_DATE, TO_CHAR(MT.CANCEL_DATE) CANCEL_DATE, 
                            nvl(SUM(DT.QUANTITY),0) * DECODE(MT.CANCEL_DATE, NULL, 1, 0) QUANTITY, mt.CURRENCY_CODE
                            ,DECODE((SELECT NVL(MAX(RATE),0)
                                        FROM OM_SIZERATE_DT WHERE ORDER_NO=MT.ORDER_NO AND STYLE_NO=MT.STYLE_NO),0,
                            (SELECT NVL(MAX(RATE),0) FROM STYLE_MT WHERE STYLE_NO=MT.STYLE_NO)
                            ,(SELECT NVL(MAX(RATE),0)
                                        FROM OM_SIZERATE_DT WHERE ORDER_NO=MT.ORDER_NO AND STYLE_NO=MT.STYLE_NO)) RATE
                            ,to_char((nvl(SUM(DT.QUANTITY),0) * (SELECT NVL(MAX(RATE),0) FROM STYLE_MT WHERE STYLE_NO=MT.STYLE_NO) * DECODE(MT.CANCEL_DATE, NULL, 1, 0)), 'FM999,999') FOB_VALUE  
                            ,(select conversion_rate from  currency_conversion_mt
                            WHERE  TRIM(UPPER(month))=TRIM(TO_CHAR(SYSDATE, 'MONTH')) AND YEAR=TO_CHAR(sysdate,'YYYY') and currency_code=MT.CURRENCY_CODE) conversion_rate   
                            ,to_char((nvl(SUM(DT.QUANTITY),0) * (SELECT NVL(MAX(RATE),0) FROM STYLE_MT WHERE STYLE_NO=MT.STYLE_NO) * DECODE(MT.CANCEL_DATE, NULL, 1, 0)) *
                            (select conversion_rate from  currency_conversion_mt
                            WHERE  TRIM(UPPER(month))=TRIM(TO_CHAR(SYSDATE, 'MONTH')) AND YEAR=TO_CHAR(sysdate,'YYYY') and currency_code=MT.CURRENCY_CODE), 'FM9999999,9999') AS INR_VALUE
                            FROM ORDER_ST_MT MT,ORDER_DT DT,BUYER_MT B,Order_MT OMT WHERE
                            (TRIM(MT.BUYER_CODE) = '{buyer_code}' OR '{buyer_code}' IS NULL) -- Allow all buyers if no buyer code is selected
                            AND TRIM(MT.BUYER_CODE) = TRIM(B.BUYER_CODE) AND TRIM(MT.BUYER_CODE) <> 'DUMMY'
                            AND MT.STYLE_NO=DT.STYLE_NO(+) 
                            AND MT.ORDER_NO=DT.ORDER_NO(+) 
                            AND MT.ORDER_NO=OMT.ORDER_NO 
                            ---AND MT.SHIPPED_STATUS = 'I'
                            AND MT.CANCEL_DATE IS NULL
                            AND DT.SHIP_DATE>=TO_DATE('{from_date}', 'YYYY-MM-DD')
                            AND  DT.SHIP_DATE<=TO_DATE('{to_date}', 'YYYY-MM-DD')
                            GROUP BY (B.BUYER_NAME,MT.BUYER_STYLE,MT.BUYER_ORDER, DT.SHIP_DATE,DT.PO_BO_NO,MT.STYLE_NO,MT.BUYER_CODE, MT.ORDER_NO, MT.DELIVERY_DATE, OMT.MERCHANDISER, MT.DUE_SEASON, MT.DUE_YEAR, MT.ORDER_DATE, MT.CANCEL_DATE, mt.CURRENCY_CODE,DT.SHIP_DATE,MT.SHIPPED_STATUS)
                            ORDER BY 1"""
             
            cursor.execute(sql_report)
            report_data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            if buyer_code:

                graph_sql = f"""SELECT 
                                    B.BUYER_NAME,
                                    TO_CHAR(DT.SHIP_DATE, 'MON-YY') AS formatted_date
                                ----- ,TO_CHAR(MT.ORDER_DATE,'MON-YY') AS ORDER_DATE
                                    
                                    ,SUM(
                                        NVL(DT.QUANTITY, 0)) AS QTY,
                                    -- FOB_VALUE Calculation
                                    SUM(
                                        NVL(DT.QUANTITY, 0) * 
                                        (SELECT NVL(MAX(RATE), 0) 
                                        FROM STYLE_MT 
                                        WHERE STYLE_NO = MT.STYLE_NO) * 
                                        DECODE(MT.CANCEL_DATE, NULL, 1, 0)
                                    ) AS FOB_VALUE,
                                    
                                    -- INR_VALUE Calculation
                                    SUM(
                                        NVL(DT.QUANTITY, 0) * 
                                        (SELECT NVL(MAX(RATE), 0) 
                                        FROM STYLE_MT 
                                        WHERE STYLE_NO = MT.STYLE_NO) * 
                                        DECODE(MT.CANCEL_DATE, NULL, 1, 0) *
                                        (SELECT CONVERSION_RATE 
                                        FROM CURRENCY_CONVERSION_MT 
                                        WHERE TRIM(UPPER(MONTH)) = TRIM(TO_CHAR(SYSDATE, 'MONTH')) 
                                        AND YEAR = TO_CHAR(SYSDATE, 'YYYY') 
                                        AND CURRENCY_CODE = MT.CURRENCY_CODE)
                                    ) AS INR_VALUE

                                FROM 
                                    ORDER_ST_MT MT
                                    JOIN ORDER_DT DT ON MT.STYLE_NO = DT.STYLE_NO (+) AND MT.ORDER_NO = DT.ORDER_NO (+)
                                    JOIN BUYER_MT B ON TRIM(MT.BUYER_CODE) = TRIM(B.BUYER_CODE)
                                    JOIN ORDER_MT OMT ON MT.ORDER_NO = OMT.ORDER_NO

                                WHERE 
                                TRIM(MT.BUYER_CODE) = '{buyer_code}'  -- Allow all buyers if no buyer code is selected
                                AND 
                                    DT.SHIP_DATE >= TO_DATE('{from_date}', 'YYYY-MM-DD')
                                    AND DT.SHIP_DATE <= TO_DATE('{to_date}', 'YYYY-MM-DD')
                                    --- AND MT.SHIPPED_STATUS = 'I'
                                    AND MT.CANCEL_DATE IS NULL
                                GROUP BY 
                                    B.BUYER_NAME, 
                                    TO_CHAR(DT.SHIP_DATE, 'MON-YY') -- Grouping by the formatted date
                                ORDER BY 
                                    TO_DATE(TO_CHAR(DT.SHIP_DATE, 'MON-YY'), 'MON-YY') """
            else:
                graph_sql = f"""SELECT 
                                    ---B.BUYER_NAME,
                                    TO_CHAR(DT.SHIP_DATE, 'MON-YY') AS formatted_date
                                ----- ,TO_CHAR(MT.ORDER_DATE,'MON-YY') AS ORDER_DATE
                                    
                                    ,SUM(
                                        NVL(DT.QUANTITY, 0)) AS QTY,
                                    -- FOB_VALUE Calculation
                                    
                                    -- INR_VALUE Calculation
                                    SUM(
                                        NVL(DT.QUANTITY, 0) * 
                                        (SELECT NVL(MAX(RATE), 0) 
                                        FROM STYLE_MT 
                                        WHERE STYLE_NO = MT.STYLE_NO) * 
                                        DECODE(MT.CANCEL_DATE, NULL, 1, 0) *
                                        (SELECT CONVERSION_RATE 
                                        FROM CURRENCY_CONVERSION_MT 
                                        WHERE TRIM(UPPER(MONTH)) = TRIM(TO_CHAR(SYSDATE, 'MONTH')) 
                                        AND YEAR = TO_CHAR(SYSDATE, 'YYYY') 
                                        AND CURRENCY_CODE = MT.CURRENCY_CODE)
                                    ) AS INR_VALUE

                                FROM 
                                    ORDER_ST_MT MT
                                    JOIN ORDER_DT DT ON MT.STYLE_NO = DT.STYLE_NO (+) AND MT.ORDER_NO = DT.ORDER_NO (+)
                                    JOIN BUYER_MT B ON TRIM(MT.BUYER_CODE) = TRIM(B.BUYER_CODE)
                                    JOIN ORDER_MT OMT ON MT.ORDER_NO = OMT.ORDER_NO

                                WHERE 
                                    DT.SHIP_DATE >= TO_DATE('{from_date}', 'YYYY-MM-DD')
                                    AND DT.SHIP_DATE <= TO_DATE('{to_date}', 'YYYY-MM-DD')
                                    ---AND MT.SHIPPED_STATUS = 'I'
                                    AND MT.CANCEL_DATE IS NULL
                                    
                                GROUP BY 
                                    ---B.BUYER_NAME, 
                                    TO_CHAR(DT.SHIP_DATE, 'MON-YY') -- Grouping by the formatted date
                                ORDER BY 
                                    TO_DATE(TO_CHAR(DT.SHIP_DATE, 'MON-YY'), 'MON-YY') """   
                                    
                buyer_names = [] 
                   
            cursor.execute(graph_sql)
            # print('---',[{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()])
            graph_values = cursor.fetchall()
            # print('graph_values',graph_values)

            if buyer_code:
                buyer_names = [buyer[0] for buyer in graph_values]
                delivery_date = [buyer[1] for buyer in graph_values]
                quantity = [int(buyer[2]) for buyer in graph_values]
                fob_value = [int(buyer[3]) for buyer in graph_values]
                inr_value = [int(buyer[4]) for buyer in graph_values]
                print('data:' ,buyer_names,delivery_date,quantity,fob_value,inr_value)
            else:
                buyer_names = []  # Empty since no buyer name in this case 
                delivery_date = [row[0] for row in graph_values]
                quantity = [int(row[1]) for row in graph_values]
                inr_value = [int(row[2]) for row in graph_values]
                fob_value = []
            
            cursor.close()
        
        context = {
            "main_buttons": True,
            'from_date': from_date,
            'to_date': to_date,
            'report_data': report_data,
            'search_indices': search_indices,
            'dropdown_buyers': dropdown_buyers,
            "buyer_names":json.dumps(buyer_names),
            "delivery_date":json.dumps(delivery_date),
            "quantity":json.dumps(quantity),
            "fob_value":json.dumps(fob_value),
            "inr_value":json.dumps(inr_value),
        }
        return render(request,'order_delivery.html',context)
    
    def post(self,request):
        return redirect('')