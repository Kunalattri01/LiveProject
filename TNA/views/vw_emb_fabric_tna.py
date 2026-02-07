from django.shortcuts import render , redirect
from django.views import View
from django.db import connections , connection , transaction
from django.http import JsonResponse 
from django.contrib import messages
from Database.models import * 
from datetime import datetime
from django.db.models import F

class EMBTnaView(View):
    def get(self,request):
        
        rights_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code__app_buyer_code")
        rights_buyer = tuple([row['buyer_code__app_buyer_code'] for row in rights_buyer])
        rights_buyer_str = ",".join([f"'{buyer}'" for buyer in rights_buyer])
        
        with connections['ORACLE'].cursor() as cursor:
            
            dropdown_sqlbuyer = f"""SELECT DISTINCT BUYER_NAME, BUYER_CODE FROM BUYER_MT WHERE BUYER_NAME NOT IN ('DUMMY') AND TRIM(BUYER_CODE) IN ({rights_buyer_str}) ORDER BY BUYER_NAME"""
            cursor.execute(dropdown_sqlbuyer)
            dropdown_buyer = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # =============================== [ Ajax for Dropdown Options ] ==========================
            if call:= request.GET.get('call'):
                if call == 'get_style':
                    
                    selectedBuyer = request.GET.get('buyer')
                    
                    if selectedBuyer:
                        dropdown_sqlstyle = f""" select DISTINCT STYLE_NO FROM order_st_mt where SHIPPED_STATUS ='I' and BUYER_CODE = '{selectedBuyer}' """
                        cursor.execute(dropdown_sqlstyle)
                        dropdown_styleNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        return JsonResponse(dropdown_styleNo,safe=False)
                    
                    else:
                        return JsonResponse([],safe=False)
                    
                    
                elif call == 'get_order':
                    
                    selectedBuyer = request.GET.get('buyer') 
                    selectedStyle = request.GET.get('style')
                    
                    if selectedBuyer and selectedStyle:
                        
                        dropdown_sqlorder = f""" select DISTINCT ORDER_NO FROM order_st_mt where SHIPPED_STATUS = 'I' AND BUYER_CODE = '{selectedBuyer}' and STYLE_NO = '{selectedStyle}' """
                        cursor.execute(dropdown_sqlorder)
                        dropdown_OrderNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(dropdown_OrderNo,safe=False)
                    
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
                                                o.Excess_Per,o.delivery_date"""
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
                        
                        # sql_Report = f""" Select B.BUYER_NAME,s.Buyer_code,s.style_no,s.order_no,s.Order_date,
                        #                     sum(o.Quantity) as ORDER_QUANTITY ,o.Excess_Per,sum(o.Adj_Quantity) as ADJUSTED_QTY,o.delivery_date
                        #                     ,M.ITEM_CODE,M.PATT_ADJ_QUANTITY
                        #                     from order_st_mt s
                        #                     join order_dt o on s.style_no=o.style_no and s.order_no=o.order_no
                        #                     join MERCH_ORDER_COLOR_DT  M ON  s.style_no=M.style_no and s.order_no=M.order_no AND O.style_no=M.style_no and O.order_no=M.order_no AND O.COLOR_COMBO=M.ORDER_COLOR
                        #                     JOIN BUYER_MT B ON S.BUYER_CODE=B.BUYER_CODE
                        #                     where s.order_no='{order_No}' AND s.style_no = '{styleNo}' and s.buyer_code = '{buyer_code}'
                        #                     group by 
                        #                     B.BUYER_NAME,s.Buyer_code,s.style_no,s.order_no,s.Order_date,
                        #                     o.Excess_Per,o.delivery_date,M.ITEM_CODE,M.PATT_ADJ_QUANTITY """
                                            
                        sql_Report = f""" SELECT P.PROC_ITEM_CODE AS ITEM_CODE,
                                            (SELECT SUM(QUANTITY) FROM PO_DT WHERE ORDER_NO = '{order_No}' AND ITEM_CODE = P.PROC_ITEM_CODE) AS PATT_ADJ_QUANTITY, P.PROCESS
                                            FROM FABRIC_PLANNING_DT P   
                                            WHERE 
                                                P.MT_ID IN(SELECT ID FROM FABRIC_PLANNING_MT  WHERE STYLE_NO='{styleNo}' AND order_no='{order_No}') 
                                                AND P.PROCESS IN('EMBROIDERY','COMP EMB')
                                            GROUP BY 
                                                P.PROC_ITEM_CODE, P.PROCESS """
                                            

                        
                        cursor.execute(sql_Report)
                        Report_Data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        print('Report_Data',Report_Data)
                        
                        if(order_No and styleNo and buyer_code):
                            
                            holiday_dates = list(Holiday.objects.filter(active=True).values_list('hoilday_date', flat=True))
                            
                            planned_record = list(fabric_tna_mt.objects.filter(
                                buyer_code=buyer_code,
                                style_no=styleNo,
                                order_no=order_No,
                                is_process = 'E'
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
                    
                # elif call == 'existing_record':
                #     order = request.GET.get('order')
                #     style = request.GET.get('style')
                #     buyer = request.GET.get('buyer')
                #     print(order,style,buyer)
                    
                #         return JsonResponse(planned_record,safe=False)
                #     else:
                #         return JsonResponse([],safe=False)

            cursor.close()
        
        context = {
            "show_input_block": True,
            "dropdown_buyer": dropdown_buyer,
            "base_rights": request.base_rights,
        }
        return render(request,"emb_fabric_tna.html",context)
        # return render(request,"fabric_tna.html",context)
    
    def post(self,request):
        
        buyer_code = request.POST.get('buyer')
        style_no = request.POST.get('style_no')
        order_no = request.POST.get('order_no')
        pcd_date = request.POST.get('pcd_date')
        extra_qty = request.POST.get('extra_qty')
        delivery_date = request.POST.get('delivery_date')
        tna_id = request.POST.get('tna_id')
        counter = request.POST.get('counter')
        is_process = 'E'
        # itemNum = request.POST.get('itemNum')

        if not tna_id:
            
            last_id = fabric_tna_mt.objects.values('tna_id').last()
            tna_id = int(last_id['tna_id']) + 1 if last_id else 1
            
        is_existing = fabric_tna_mt.objects.filter(buyer_code = buyer_code, style_no = style_no, order_no = order_no,is_process = 'P')
        entry_by =  Employee.objects.get(empcode = request.session.get('userid')).empcode
        entry_date = datetime.now()

        if not is_existing.exists():
            try:
                
                with transaction.atomic():
                    
                    with connection.cursor() as cursor:

                            
                                cursor.execute("""
                                    INSERT INTO fabric_tna_mt (tna_id, buyer_code, style_no, order_no, delivery_date, pcd_date, entry_by, entry_date, is_process, Ex_Order_Qty)
                                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                                """, [tna_id, buyer_code, style_no, order_no, delivery_date, pcd_date, entry_by, entry_date, is_process, extra_qty])
                                
                                for x in range(10):
                                    item_code = request.POST.get(f'item_code[{x}]') 
                                    print(item_code) 
                                    
                                    for i in range(int(counter)):
                            
                                        plan_date = request.POST.get(f'plan_date[{i}]')  
                                        plan_qty = request.POST.get(f'plan_qty_{x}_{i}') or 0
                                        print('plan_date',plan_date)
                                        print('plan_qty',plan_qty)

                                        # Only insert if all necessary fields are present
                                        if item_code and plan_date and float(plan_qty)>0:
                                            cursor.execute("""
                                                INSERT INTO fabric_tna_dt(tna_id, item_code, plan_date, plan_qty)
                                                VALUES (%s, %s, %s, %s)
                                            """, [tna_id, item_code, plan_date, plan_qty])
                                            
                        #                 else:
                        #                     # If any required data is missing, raise an exception to roll back the transaction
                        #                     raise ValueError("Missing required item code, plan date, or plan quantity")
                                messages.success(request,f'Data has been Saved Successfully {order_no}')
                                return redirect('EMBTNAPage')
                            
                            
            except Exception as e:
                # transaction.set_rollback(True)
                messages.warning(request,"OOPS! Failed to Save the data")
                return redirect('EMBTNAPage')
        else: 
            messages.warning(request,'Entry for the Style already exists')    
            return redirect('EMBTNAPage')
