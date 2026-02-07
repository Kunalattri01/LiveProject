from django.shortcuts import render , redirect
from django.views import View
from django.db import connections , connection , transaction
from django.http import JsonResponse 
from django.contrib import messages
from Database.models import * 
from datetime import datetime
from django.db.models import F

class FabricTnaView(View):
    def get(self, request):
        
        rights_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code__app_buyer_code")
        rights_buyer = tuple([row['buyer_code__app_buyer_code'] for row in rights_buyer])
        rights_buyer_str = ",".join([f"'{buyer}'" for buyer in rights_buyer])
        
        with connections['ORACLE'].cursor() as cursor:
            
            sql_buyers = f""" SELECT DISTINCT BUYER_NAME, BUYER_CODE FROM BUYER_MT where buyer_name <>'DUMMY' AND TRIM(BUYER_CODE) IN ({rights_buyer_str}) ORDER BY  BUYER_NAME """
            cursor.execute(sql_buyers)
            dropdown_buyer = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # =============================== [ Ajax for Dropdown Options ] ==========================
            if call:= request.GET.get('call'):
                if call == 'get_dropdown':
                    
                    selectedBuyer = request.GET.get('buyer') 
                    selectedStyle = request.GET.get('style')
                    
                    if selectedBuyer and selectedStyle:
                        
                        dropdown_sqlorder = f""" select DISTINCT ORDER_NO FROM order_st_mt where SHIPPED_STATUS = 'I' AND BUYER_CODE = '{selectedBuyer}' and STYLE_NO = '{selectedStyle}' """
                        cursor.execute(dropdown_sqlorder)
                        dropdown_OrderNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(dropdown_OrderNo,safe=False)
                    
                    elif selectedBuyer:
                        
                        dropdown_sqlstyle = f""" select DISTINCT STYLE_NO FROM order_st_mt where SHIPPED_STATUS ='I' and BUYER_CODE = '{selectedBuyer}' """
                        cursor.execute(dropdown_sqlstyle)
                        dropdown_styleNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(dropdown_styleNo,safe=False)
                    
                    else:
                        return JsonResponse([],safe=False)
                    
                # ==================================== [ Input Fields Fetched ] ==================================
                elif call == 'get_inputData':
                    
                    order_No = request.GET.get('orderNo')
                    buyer_code = request.GET.get('buyerName')
                    styleNo = request.GET.get('StyleNo')

                    if order_No and buyer_code and styleNo:
                        
                        sql_inputdata = f"""  select B.BUYER_NAME,s.Buyer_code,s.style_no,s.order_no,s.Order_date,
                                                sum(o.Quantity) as ORDER_QUANTITY ,o.Excess_Per,sum(o.Adj_Quantity) as ADJUSTED_QTY,o.delivery_date
                                                from order_st_mt s
                                                join order_dt o on s.style_no=o.style_no and s.order_no=o.order_no
                                                JOIN BUYER_MT B ON S.BUYER_CODE=B.BUYER_CODE
                                                where s.order_no='{order_No}' AND s.style_no = '{styleNo}' AND s.buyer_code = '{buyer_code}'
                                                group by 
                                                B.BUYER_NAME,s.Buyer_code,s.style_no,s.order_no,s.Order_date,
                                                o.Excess_Per,o.delivery_date """
                                                
                        cursor.execute(sql_inputdata)
                        InputData = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(InputData,safe=False)
                    
                    else:
                        return JsonResponse([],safe=False)
                    
                # ==================================== [ Get Planning/Planned Record] ================================
                elif call == 'get_planning':
                    
                    order_No = request.GET.get('orderNo')
                    buyer_code = request.GET.get('buyerName')
                    styleNo = request.GET.get('StyleNo')
                    
                    if order_No and buyer_code and styleNo:
                        
                        sql_Report = f""" Select B.BUYER_NAME,s.Buyer_code,s.style_no,s.order_no,s.Order_date,
                                            sum(o.Quantity) as ORDER_QUANTITY ,o.Excess_Per,sum(o.Adj_Quantity) as ADJUSTED_QTY,o.delivery_date
                                            ,M.ITEM_CODE,M.PATT_ADJ_QUANTITY
                                            from order_st_mt s
                                            join order_dt o on s.style_no=o.style_no and s.order_no=o.order_no
                                            join MERCH_ORDER_COLOR_DT  M ON  s.style_no=M.style_no and s.order_no=M.order_no AND O.style_no=M.style_no and O.order_no=M.order_no AND O.COLOR_COMBO=M.ORDER_COLOR
                                            JOIN BUYER_MT B ON S.BUYER_CODE=B.BUYER_CODE
                                            where s.order_no='{order_No}' AND s.style_no = '{styleNo}' and s.buyer_code = '{buyer_code}'
                                            group by 
                                            B.BUYER_NAME,s.Buyer_code,s.style_no,s.order_no,s.Order_date,
                                            o.Excess_Per,o.delivery_date,M.ITEM_CODE,M.PATT_ADJ_QUANTITY """
                                            
                        # sql_Report = f""" select B.BUYER_NAME,s.Buyer_code,s.style_no,s.order_no,s.Order_date,
                        #                     sum(o.Quantity) as ORDER_QUANTITY ,o.Excess_Per,sum(o.Adj_Quantity) as ADJUSTED_QTY,o.delivery_date
                        #                     ,M.ITEM_CODE,M.PATT_ADJ_QUANTITY
                        #                     from order_st_mt s
                        #                     join order_dt o on s.style_no=o.style_no and s.order_no=o.order_no
                        #                     join ORDER_REQ  M ON  s.style_no=M.style_no and s.order_no=M.order_no AND O.style_no=M.style_no and O.order_no=M.order_no AND O.COLOR_COMBO=M.ORDER_COLOR  AND M.PROCESS_NAME = 'EMBROIDERY'
                        #                     JOIN BUYER_MT B ON S.BUYER_CODE=B.BUYER_CODE
                        #                     where s.order_no='{order_No}' AND s.style_no = '{styleNo}' and s.buyer_code = '{buyer_code}' 
                        #                     group by 
                        #                     B.BUYER_NAME,s.Buyer_code,s.style_no,s.order_no,s.Order_date,
                        #                     o.Excess_Per,o.delivery_date,M.ITEM_CODE,M.PATT_ADJ_QUANTITY """
                        
                        cursor.execute(sql_Report)
                        Report_Data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        if(order_No and styleNo and buyer_code):
                            
                            holiday_dates = list(Holiday.objects.filter(active=True).values_list('hoilday_date', flat=True))
                            
                            planned_record = list(fabric_tna_mt.objects.filter(
                                buyer_code=buyer_code,
                                style_no=styleNo,
                                order_no=order_No,
                                is_process = 'P'
                            ).prefetch_related(
                                models.Prefetch('fabric_tna_mts', queryset=fabric_tna_dt.objects.all())
                            ).values(item_code = F('fabric_tna_mts__item_code'),plan_date = F('fabric_tna_mts__plan_date'), plan_qty = F('fabric_tna_mts__plan_qty')))
                            
                        context = {
                            'data' :  Report_Data,
                            'saved_data' : planned_record,
                            'holiday_dates': holiday_dates
                        }
                        return JsonResponse(context,safe=False)
                    else:
                        return JsonResponse([],safe=False)
                
            cursor.close()
        
        context = {
            "show_input_block": True,
            "dropdown_buyer":dropdown_buyer,
            "base_rights":request.base_rights,
        }
        return render(request,"fabric_tna.html",context)
    
    def post(self,request):
        
        entry_by =  request.session.get('userid')
        entry_date = datetime.now()
        
        counter = request.POST.get('counter')
        itemNum = request.POST.get('itemNum')
        
        buyer_code = request.POST.get('buyer')
        style_no = request.POST.get('style_no')
        order_no = request.POST.get('order_no')
        pcd_date = request.POST.get('pcd_date')
        extra_qty = request.POST.get('extra_qty')
        delivery_date = request.POST.get('delivery_date')
        tna_id = request.POST.get('tna_id')
        is_process = 'P'
        
        saved_flag = False
        
        is_existing = fabric_tna_mt.objects.filter(buyer_code = buyer_code, style_no = style_no, order_no = order_no,is_process = 'P')

        try:
                
            with transaction.atomic():
        
                if not is_existing.exists():
                    
                    last_id = fabric_tna_mt.objects.values('tna_id').last()
                    tna_id = int(last_id['tna_id']) + 1 if last_id else 1
                    
                    with connection.cursor() as cursor:

                        cursor.execute("""
                                INSERT INTO fabric_tna_mt (tna_id, buyer_code, style_no, order_no, delivery_date, pcd_date, entry_by, entry_date, is_process, Ex_Order_Qty)
                                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """, [tna_id, buyer_code, style_no, order_no, delivery_date, pcd_date, entry_by, entry_date, is_process, extra_qty])

                        saved_flag = True
                        
                        cursor.close()
                    
                else:
                    tna_id = is_existing.first().tna_id
                    
                with connection.cursor() as cursor:
                    
                    for x in range(int(itemNum)):
                        item_code = request.POST.get(f'item_code[{x}]') 
                        
                        if item_code:
                            
                            cursor.execute("""
                                    DELETE FROM FABRIC_TNA_DT WHERE TNA_ID = %s and Item_code = %s
                                """, (tna_id, item_code))
                            
                            for i in range(int(counter)):
                    
                                plan_date = request.POST.get(f'plan_date[{i}]')  
                                plan_qty = request.POST.get(f'plan_qty_{x}_{i}') or 0

                                # Only insert if all necessary fields are present
                                if item_code and plan_date and float(plan_qty) > 0:
                                    
                                    cursor.execute("""
                                        INSERT INTO fabric_tna_dt(tna_id, item_code, plan_date, plan_qty)
                                        VALUES (%s, %s, %s, %s)
                                    """, [tna_id, item_code, plan_date, plan_qty])

                                    saved_flag = True
        except Exception as e:
            # transaction.set_rollback(True)
            messages.warning(request, "OOPS! Failed to Save the data")
            return redirect('FabricTNAPage')
        
        if saved_flag:
            messages.success(request,f'Data has been Saved Successfully {order_no}')    
    
        return redirect('FabricTNAPage')