from django.views import View
from django.shortcuts import render , redirect
from Database.models import * 
from django.db.models import F
from datetime import datetime
from django.db import connections, connection, transaction
from django.contrib import messages
from django.http import JsonResponse

class TrimsTNAView(View):
    def get(self,request):
        
        dropdown_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",
                            user_id = request.session.get('userid')).values(apps_buyer_code = F("buyer_code__app_buyer_code"),
                                buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
                            
        # =============================== [ Ajax for Dropdown Options ] ==========================
        if call:= request.GET.get('call'):
            if call == 'get_style':
                selectedBuyer = request.GET.get('buyer')
                
                if selectedBuyer:
                    
                    with connections['ORACLE'].cursor() as cursor:
                            
                        dropdown_sqlstyle = f""" select DISTINCT STYLE_NO FROM order_st_mt where SHIPPED_STATUS ='I' and TRIM(BUYER_CODE) = '{selectedBuyer}' """
                        cursor.execute(dropdown_sqlstyle)
                        dropdown_styleNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()
                        return JsonResponse(dropdown_styleNo,safe=False)
                        
                else:
                    return JsonResponse([],safe=False)
                
            elif call == 'get_order':
                
                selectedBuyer = request.GET.get('buyer') 
                selectedStyle = request.GET.get('style')
                
                if selectedBuyer and selectedStyle:
                    
                    with connections['ORACLE'].cursor() as cursor:
                        
                        dropdown_sqlorder = f""" select DISTINCT ORDER_NO FROM order_st_mt where SHIPPED_STATUS = 'I' AND TRIM(BUYER_CODE) = '{selectedBuyer}' and STYLE_NO = '{selectedStyle}' """
                        cursor.execute(dropdown_sqlorder)
                        dropdown_OrderNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()
                        
                    return JsonResponse(dropdown_OrderNo,safe=False)
                
                else:
                    return JsonResponse([],safe=False)
            # ==================================== [ Input Fields Fetched ] ==================================
            elif call == 'get_inputData':
                
                buyer_code = request.GET.get('buyerName')
                styleNo = request.GET.get('StyleNo')
                order_No = request.GET.get('orderNo')

                if order_No and buyer_code and styleNo:
                    
                    with connections['ORACLE'].cursor() as cursor:
                    
                        sql_inputdata = """  select B.BUYER_NAME,s.Buyer_code,s.style_no,s.order_no,s.Order_date,
                                                sum(o.Quantity) as ORDER_QUANTITY ,o.Excess_Per,sum(o.Adj_Quantity) as ADJUSTED_QTY,o.delivery_date
                                                from order_st_mt s
                                                join order_dt o on s.style_no=o.style_no and s.order_no=o.order_no
                                                JOIN BUYER_MT B ON S.BUYER_CODE=B.BUYER_CODE
                                                where s.order_no = %s AND s.style_no = %s AND TRIM(s.buyer_code) = %s
                                                group by 
                                                B.BUYER_NAME,s.Buyer_code,s.style_no,s.order_no,s.Order_date,
                                                o.Excess_Per,o.delivery_date"""
                        cursor.execute(sql_inputdata, (order_No, styleNo, buyer_code))
                        InputData = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                        # ------------------------- [ trims type dropdown ] ----------------------------
                        sql_trims = """ select Distinct i.ITEM_GROUP
                                            From OM_TRIM_DT D
                                            JOIN ITEM_MT I ON D.SUB_DESC = I.ITEM_CODE
                                            where d.order_no = %s Order by i.ITEM_GROUP """
                                            
                        cursor.execute(sql_trims, (order_No, ))
                        dropdown_trims = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()
                    
                    context = { 'InputData' : InputData, 'dropdown_trims' : dropdown_trims }
                    
                    return JsonResponse(context, safe=False)
                else:
                    return JsonResponse([],safe=False)
                
            elif call == 'get_planning':
                
                order_No = request.GET.get('orderNo')
                buyer_code = request.GET.get('buyerName')
                styleNo = request.GET.get('StyleNo')
                TrimsType = request.GET.get('TrimsType')
                
                print('order_No :', order_No)
                print('buyer_code :', buyer_code)
                print('styleNo :', styleNo)
                print('TrimsType :', TrimsType)
                
                if order_No and buyer_code and styleNo and TrimsType:
                    
                    with connections['ORACLE'].cursor() as cursor:
                        
                        sql_report = """ Select O.AUTHENTICATE,O.ITEM_VERIFY_DATE, I.ITEM_GROUP,D.SUB_DESC AS ITEM_CODE,D.AVERAGE,D.RATE AS ITEM_PRICE
                                                ,PD.PRICE AS PO_PRICE,d.UOM,O.ADJUSTED_QUANTITY AS REQ_QTY
                                                ,NVL(SUM(DISTINCT PD.QUANTITY),0) AS PO_QTY, NVL(SUM(RD.QTY),0) AS RCV_QTY
                                                ,V.VENDOR_NAME,PM.PO_NO,PM.PO_DATE
                                                ,PD.UOM AS PO_UOM,
                                                (NVL(SUM(DISTINCT PD.QUANTITY),0) - NVL(SUM(RD.QTY),0)) AS  BAL_QTY,
                                                ROUND((NVL(SUM(RD.QTY), 0) / NVL(SUM(DISTINCT PD.QUANTITY), 1)) * 100 / 0.05) * 0.05 AS BAL_PERC
                                                
                                                From OM_TRIM_DT D
                                                JOIN ITEM_MT I ON D.SUB_DESC=I.ITEM_CODE
                                                
                                                LEFT JOIN ORDER_REQ O ON O.ORDER_NO=D.ORDER_NO AND O.SUB_DESCRIPTION=D.SUB_DESC AND I.ITEM_GROUP=O.ITEM_GROUP
                                                LEFT JOIN po_dt PD ON D.ORDER_NO=PD.ORDER_NO AND D.SUB_DESC=PD.ITEM_CODE
                                                LEFT JOIN PO_MT PM ON PD.PO_NO=PM.PO_NO
                                                LEFT JOIN APVENDOR_MT V ON PM.VENDOR_CODE=V.VENDOR_CODE
                                                LEFT JOIN RCV_ORD_DT RD ON D.SUB_DESC=RD.ITEM_CODE AND PD.ITEM_CODE=RD.ITEM_CODE AND PD.PO_NO=RD.PO_NO AND D.ORDER_NO=RD.ORDER_NO

                                                Where  D.order_no = %s and i.item_group = %s  -- In ('LACE')
                                                GROUP BY I.ITEM_GROUP,D.SUB_DESC ,D.AVERAGE,D.RATE,PD.PRICE,d.UOM,O.ADJUSTED_QUANTITY  
                                                ,V.VENDOR_NAME,PM.PO_NO,PM.PO_DATE
                                                ,PD.UOM ,I.BUY_UOM, O.AUTHENTICATE, O.ITEM_VERIFY_DATE
                                                ORDER BY I.ITEM_GROUP """
                                                
                        cursor.execute(sql_report, (order_No, TrimsType))
                        report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

                        cursor.close()
                        
                    # ----------------------- [ holiday data ] --------------------------
                    holiday_dates = list(Holiday.objects.filter(active=True).values_list('hoilday_date', flat=True))
                    
                    
                    with connection.cursor() as cursor:
                        
                        # ----------------------- [ Saved Records ] --------------------------
                        sql_saved = """ Select Mt.Tna_Id, Mt.Buyer_Code, Mt.Style_No, Mt.Order_No, Mt.Delivery_Date, Mt.Pcd_Date, Mt.Entry_Date, Mt.Entry_by, Mt.Trims_Type,
                                            Dt.item_code, Dt.plan_date, Dt.plan_qty
                                            from Trims_TNA_Mt Mt
                                            Join Trims_TNA_Dt Dt ON Mt.Tna_Id = Dt.Tna_Id
                                            Where Mt.Buyer_Code = %s and Mt.Style_No = %s and Mt.Order_No = %s and Mt.Trims_Type = %s """
                                            
                        cursor.execute(sql_saved, (buyer_code, styleNo, order_No, TrimsType))
                    
                        saved_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        cursor.close()
                        
                    context = { 'data' : report_data, 'holiday_dates': holiday_dates, 'saved_data' : saved_data }
                    
                    return JsonResponse(context, safe=False)
                else:
                    return JsonResponse([],safe=False)
                    
        
        context = {
            'base_rights': request.base_rights,
            'show_input_block': True,
            'dropdown_buyer': dropdown_buyer,
        }
        return render(request, "trims_tna.html", context)
    
    def post(self, request):
        
        entry_by = request.session.get('userid')
        entry_date = datetime.now()
        
        counter = request.POST.get('counter') or 0
        itemNum = request.POST.get('itemNum') or 0
        
        buyer_code = request.POST.get('buyer')
        style_no = request.POST.get('style_no')
        order_no = request.POST.get('order_no')
        pcd_date = request.POST.get('pcd_date')
        delivery_date = request.POST.get('delivery_date')
        trims_type = request.POST.get('trims_type')
        tna_id = request.POST.get('tna_id')
        
        saved_flag = False
        
        
        print('entry_by : ', entry_by)
        print('entry_date : ', entry_date)
        
        print('counter : ', counter)
        print('buyer_code : ', buyer_code)
        print('style_no : ', style_no)
        print('order_no : ', order_no)
        print('pcd_date : ', pcd_date)
        print('delivery_date : ', delivery_date)
        print('trims_type : ', trims_type)
        print('tna_id : ', tna_id)
        print('itemNum : ', itemNum)
        
        with transaction.atomic():
            try:
                with connection.cursor() as cursor:
                    
                    # ---------------------------------- [ Check if already Saved ] ----------------------
                    sql_dtl = """ Select Tna_Id from Trims_TNA_Mt where Buyer_Code = %s and Style_No = %s and Order_No = %s and Trims_Type = %s """
                    cursor.execute(sql_dtl, (buyer_code, style_no, order_no, trims_type))
                    is_saved = cursor.fetchone()
                    
                    if not is_saved:
                    
                        # ---------------------------------- [ Generates Next Tna_Id ] ----------------------
                        sql_id = """ Select ISNULL(MAX(Tna_Id) + 1 , 1) AS Tna_Id from Trims_TNA_Mt """
                        cursor.execute(sql_id)
                        tna_id = cursor.fetchone()[0]
                        
                        # ---------------------------------- [ Insert into Trims_TNA_Mt ] ----------------------
                        insert_mt = """ Insert into Trims_TNA_Mt(Tna_Id, Buyer_Code, Style_No, Order_No, Delivery_Date, Pcd_Date, Entry_Date, Entry_by, Trims_Type) 
                                            Values(%s, %s, %s, %s, %s, %s, %s, %s, %s) """
                                            
                        cursor.execute(insert_mt, (tna_id, buyer_code, style_no, order_no, delivery_date, pcd_date, entry_date, entry_by, trims_type))
                        
                        saved_flag = True
                        
                    else:
                        
                        tna_id = is_saved[0]
                        cursor.execute(""" Delete from Trims_TNA_Dt where Tna_Id = %s """, [tna_id])
                        
                    for x in range(int(itemNum)):
                        
                        item_code = request.POST.get(f'item_code_{x}') 
                        print(item_code) 
                        
                        for i in range(int(counter)):
                
                            plan_date = request.POST.get(f'plan_date_{i}')  
                            plan_qty = request.POST.get(f'plan_qty_{x}_{i}') or 0
                            
                            print('plan_date',plan_date)
                            print('plan_qty',plan_qty)

                            # Only insert if all necessary fields are present
                            if item_code and plan_date and float(plan_qty) > 0:
                                                        
                                cursor.execute("""
                                        Insert into Trims_TNA_Dt (Tna_Id, Item_Code, Plan_Date, Plan_Qty) Values(%s, %s, %s, %s)
                                    """, [tna_id, item_code, plan_date, plan_qty])
                                
                                saved_flag = True
                    
            except Exception as e:
                print(f"Error while saving Trims TNA: {e}")
                messages.warning(request, 'Unable to Save the Data')           
        if saved_flag:
            messages.success(request, 'Data Has been Saved Successfully')

        return redirect('TrimsTNAPage')