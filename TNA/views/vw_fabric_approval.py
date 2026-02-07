from django.shortcuts import render , redirect
from django.views import View
from django.db import connections
from django.http import JsonResponse
from Database.models import *

class FabricApprovalView(View):
    def get(self,request):
        
        buyer = request.GET.get("buyer")
        style = request.GET.get('style_no')
        order = request.GET.get('order_no')
        
        # ================== [ ORACLE CONNECTION ] ===========================
        
        with connections['ORACLE'].cursor() as cursor:
            
            dropdown_sqlbuyer = f"""select DISTINCT BUYER_NAME,BUYER_CODE FROM BUYER_MT  ORDER BY  BUYER_NAME"""
            cursor.execute(dropdown_sqlbuyer)
            dropdown_buyer = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            dropdown_sqlstyleNo = f"""select DISTINCT STYLE_NO FROM order_st_mt where SHIPPED_STATUS ='I' and BUYER_CODE = '{buyer}' """
            cursor.execute(dropdown_sqlstyleNo)
            dropdown_styleNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            dropdown_sqlorderNo = f""" select DISTINCT ORDER_NO FROM order_st_mt where SHIPPED_STATUS = 'I' AND BUYER_CODE = '{buyer}' and STYLE_NO = '{style}' """
            cursor.execute(dropdown_sqlorderNo)
            dropdown_OrderNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            if call:= request.GET.get('call'):
                buyerName = request.GET.get('buyerName')
                StyleNo = request.GET.get('StyleNo')
                OrderNo = request.GET.get('OrderNo')
                
                if call == 'get_data' and buyerName and StyleNo and OrderNo:
                    
            
                    sql = f""" SELECT style_no,order_no,item_code,sum(patt_adj_quantity)  FROM MERCH_ORDER_COLOR_DT 
                                WHERE ORDER_NO IN(SELECT ORDER_NO FROM ORDER_ST_MT WHERE BUYER_CODE ='{buyerName}' AND STYLE_NO='{StyleNo}' AND  ORDER_NO ='{OrderNo}')
                                AND  ITEM_CODE IN(SELECT ITEM_CODE FROM ITEM_MT WHERE ITEM_GROUP='FABRIC'  )
                                group by 
                                style_no,order_no,item_code
                            """
                    cursor.execute(sql)
                    data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    return JsonResponse(data,safe=False)
                
                else:
                    return JsonResponse([],safe=False)

            cursor.close()
            
            # ================== [ Default Data ] ============================
            fab_Activity = FabricActivity.objects.filter(active=True).values("activity_code","activity_name")
            
        context = {
            "show_input_block": True,
            "dropdown_buyer":dropdown_buyer,
            "dropdown_styleNo":dropdown_styleNo,
            "dropdown_OrderNo":dropdown_OrderNo,
            "fab_Activity":fab_Activity,
            'base_rights': request.base_rights,
            
        }
        return render(request,"fabric_approval.html",context)
    def post(self , request):
        return redirect("FabricApprovalPage")