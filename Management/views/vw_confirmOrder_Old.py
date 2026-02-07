from django.views import View
from django.shortcuts import render , redirect
from django.db import connections
import datetime 
import json

class ConfirmOrderView(View):
    def get(self, request):
        
        # ========================= [ Oracle Connection ] ============================
              
        with connections['ORACLE'].cursor() as cursor:
            
            from_date =  request.GET.get('from_date') or datetime.datetime.now().date() - datetime.timedelta(30)
            to_date =  request.GET.get('to_date') or datetime.datetime.now().date() 
            buyer_code = request.GET.get('buyer') 
             
            # ========================= [Report Data Query] ================================
            
            sql = f""" SELECT B.BUYER_NAME,MT.BUYER_CODE, MT.STYLE_NO, MT.ORDER_NO, 
                        (SELECT STYLE_GROUP FROM STYLE_MT WHERE STYLE_NO=MT.STYLE_NO) STYLE_TYPE , 
                        TO_DATE(MT.DELIVERY_DATE,'YYYY-MM-DD HH24:MI:SS') DELIVERY_DATE, 
                        OMT.MERCHANDISER, MT.DUE_SEASON, MT.DUE_YEAR 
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
                        --(MT.BUYER_CODE = B.BUYER_CODE OR '{buyer_code}' IS NOT NULL)
                        (MT.BUYER_CODE = '{buyer_code}' OR '{buyer_code}' IS NULL) -- Allow all buyers if no buyer code is selected
                        AND MT.BUYER_CODE = B.BUYER_CODE AND MT.BUYER_CODE <> 'DUMMY'
                        AND MT.STYLE_NO=DT.STYLE_NO(+) 
                        AND MT.ORDER_NO=DT.ORDER_NO(+) 
                        AND MT.ORDER_NO=OMT.ORDER_NO 
                        ---AND MT.SHIPPED_STATUS = 'I'
                        AND MT.CANCEL_DATE IS NULL
                        AND MT.ORDER_DATE>=TO_DATE('{from_date}', 'YYYY-MM-DD')
                        AND  MT.ORDER_DATE<=TO_DATE('{to_date}', 'YYYY-MM-DD')
                        GROUP BY (B.BUYER_NAME, MT.STYLE_NO,MT.BUYER_CODE, MT.ORDER_NO, MT.DELIVERY_DATE, OMT.MERCHANDISER, MT.DUE_SEASON, MT.DUE_YEAR, MT.ORDER_DATE, MT.CANCEL_DATE, mt.CURRENCY_CODE)
                        ORDER BY 1 """
            cursor.execute(sql) 
            data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            # ========================= [ Dropdown Query ] =================================
            
            sql_buyers = f"""SELECT DISTINCT BUYER_NAME, BUYER_CODE FROM BUYER_MT where buyer_name <>'DUMMY' ORDER BY  BUYER_NAME"""
            cursor.execute(sql_buyers)
            dropdown_buyers = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            graph_sql = f"""SELECT 
                                substr(B.BUYER_NAME,1,30) BUYER_NAME,
                                SUM(NVL(DT.QUANTITY, 0) * 
                                    NVL((SELECT NVL(MAX(RATE), 0) FROM STYLE_MT WHERE STYLE_NO = MT.STYLE_NO), 0) *
                                    DECODE(MT.CANCEL_DATE, NULL, 1, 0) *
                                    NVL((SELECT conversion_rate FROM currency_conversion_mt
                                        WHERE TRIM(UPPER(month)) = TRIM(TO_CHAR(SYSDATE, 'MONTH')) 
                                        AND YEAR = TO_CHAR(sysdate, 'YYYY') 
                                        AND currency_code = MT.CURRENCY_CODE), 1)
                                ) AS TOTAL_INR_VALUE,
                                SUM(NVL(DT.QUANTITY, 0)) AS TOTAL_QUANTITY -- Adding SUM of QUANTITY here
                            FROM 
                                ORDER_ST_MT MT
                                LEFT JOIN ORDER_DT DT ON MT.ORDER_NO = DT.ORDER_NO AND MT.STYLE_NO = DT.STYLE_NO
                                JOIN BUYER_MT B ON MT.BUYER_CODE = B.BUYER_CODE
                                JOIN Order_MT OMT ON MT.ORDER_NO = OMT.ORDER_NO
                            WHERE 
                                MT.ORDER_DATE >= TO_DATE('{from_date}', 'YYYY-MM-DD')
                                AND MT.ORDER_DATE <= TO_DATE('{to_date}', 'YYYY-MM-DD')
                                ---AND MT.BUYER_CODE<>'DUMMY'
                                AND MT.SHIPPED_STATUS = 'I'
                                AND MT.CANCEL_DATE IS NULL
                            GROUP BY 
                                B.BUYER_NAME
                            ORDER BY 
                                B.BUYER_NAME
                            """

            
            cursor.execute(graph_sql)
            graph_values = cursor.fetchall()
            # print("fourth                   ",inr_sum)
            
            # Fetch buyer names and values into separate variables
            buyer_names = [buyer[0] for buyer in graph_values]  # List of buyer names
            INR_sum = [float(buyer[1]) for buyer in graph_values]  # List of values converted to float
            quantity_sum = [int(buyer[2]) for buyer in graph_values]
        
            cursor.close() 
            # print(data)
        
        search_indices = list(range(17))   
        context = {
            "main_buttons":True,
            "from_date":from_date,
            "to_date":to_date,
            "data":data,
            "dropdown_buyers":dropdown_buyers,
            "INR_sum":json.dumps(INR_sum), 
            "buyer_names":json.dumps(buyer_names),
            "quantity_sum":json.dumps(quantity_sum),
            'base_rights': request.base_rights,
            'search_indices':search_indices,
        }
        
        return render(request,"ConfirmOrder.html", context)
    
    def post(self , request):
        
        return redirect("ConfirmOrderPage")