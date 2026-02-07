from django.views import View
from django.shortcuts import render , redirect
from django.db import connections
from Database.models import *
from django.db.models import F
from django.http import JsonResponse
import datetime

class ForwardBookingView(View):
    def get(self,request):
        
        from_date =  request.GET.get('from_date') or datetime.datetime.now().date() - datetime.timedelta(30)
        to_date =  request.GET.get('to_date') or datetime.datetime.now().date()
        
        rights_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code__app_buyer_code")
        rights_buyer = tuple([row['buyer_code__app_buyer_code'] for row in rights_buyer])
        rights_buyer_str = ",".join([f"'{buyer}'" for buyer in rights_buyer])
        
        # ================================= [ ORACLE CONNECTION ] ===========================
        
        with connections['ORACLE'].cursor() as cursor:
                        
            sql_buyers = f""" SELECT DISTINCT BUYER_NAME, TRIM(BUYER_CODE) AS BUYER_CODE FROM BUYER_MT where buyer_name <>'DUMMY' AND TRIM(BUYER_CODE) IN ({rights_buyer_str}) ORDER BY  BUYER_NAME """

            cursor.execute(sql_buyers)
            dropdown_buyers = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # ================ [ ajax for the detailed report ] ========================
            
            if call:= request.GET.get('call'):
                FromDate = request.GET.get('from_date')
                ToDate = request.GET.get('to_date')
                buyercode = request.GET.get('buyer')
                currency = request.GET.get('currency')
                
                if call == 'get_report':
                    
                    # (MT.BUYER_CODE = '{buyer_code}' OR '{buyer_code}' IS NULL) -- Allow all buyers if no buyer code is selected
            
                    sql =  f""" SELECT B.BUYER_NAME,
                                    OMT.MERCHANDISER,
                                    nvl(SUM(DT.QUANTITY),0) QUANTITY, mt.CURRENCY_CODE
                                    FROM ORDER_ST_MT MT,ORDER_DT DT,BUYER_MT B,Order_MT OMT
                                    WHERE MT.BUYER_CODE=B.BUYER_CODE
                                    AND MT.STYLE_NO=DT.STYLE_NO(+) 
                                    AND MT.ORDER_NO=DT.ORDER_NO(+) 
                                    AND MT.ORDER_NO=OMT.ORDER_NO 
                                    AND MT.ORDER_DATE>=TO_DATE('{FromDate}', 'YYYY-MM-DD') 
                                    AND  MT.ORDER_DATE<=TO_DATE( '{ToDate}', 'YYYY-MM-DD')
                                    --AND NVL(OMT.MERCHANDISER,'~')=?
                                    AND MT.CANCEL_DATE IS NULL   
                                    AND B.BUYER_CODE <> 'DUMMY'
                                    AND (NVL(mt.BUYER_CODE,'~')= '{buyercode}' OR '{buyercode}' IS NULL)
                                    AND  (mt.CURRENCY_CODE = '{currency}' OR '{currency}' IS NULL)
                                    --AND MT.DUE_SEASON IN('SS25' ,'SS24')
                                    ---AND MT.DUE_YEAR=?  
                                    GROUP BY (B.BUYER_NAME, OMT.MERCHANDISER,mt.CURRENCY_CODE)
                                    ORDER BY 1 """
                                    
                    cursor.execute(sql)
                    print(sql)
                    data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    print(data)
                    return JsonResponse(data, safe=False)
                
                else:
                    return JsonResponse([], safe=False)
            
            # if call:= request.GET.get('call'):
            #     buyername = request.GET.get('buyer')
                
            #     if call == 'get_currency' and buyername:
            sql_currency = f""" select * from CURRENCY_MT where  IS_ACTIVE = 'Y' """
            cursor.execute(sql_currency)
            dropdown_currency = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            print(dropdown_currency)
            
            cursor.close()
        
        context = {
            # "main_buttons":True,
            "show_input_block": True,
            "base_rights":request.base_rights,
            "from_date":from_date,
            "to_date":to_date,
            "dropdown_buyers":dropdown_buyers,
            "dropdown_currency":dropdown_currency,
        }
        return render(request,"forward_booking.html",context)
    
    def post(self,request):
        return redirect("ForwardBookingPage")