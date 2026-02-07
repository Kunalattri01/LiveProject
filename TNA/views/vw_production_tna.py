from django.shortcuts import render, redirect
from django.views import View
from Database.models import *
from django.db import connections, connection
from django.http import JsonResponse
from datetime import date, datetime
from django.contrib import messages
import json

class ProductionTnaView(View):  
    def get(self, request):
        
        login_person = request.session.get('userid')
        
        with connection.cursor() as cursor:
            # =========================== [ Fetching Dropdown values ] ========================================
            
            # sql_unit = f""" SELECT DISTINCT P.PLANNING_UNIT,U.UNIT_NAME FROM PPC_ALLOCATE P
            #                 join Unit U on P.PLANNING_UNIT = U.UNIT_CODE
            #                 ORDER BY U.UNIT_NAME """
            # cursor.execute(sql_unit)
            
            sql_unit = """ SELECT DISTINCT P.PLANNING_UNIT, U.UNIT_NAME FROM PPC_ALLOCATE P
                                join Unit U on P.PLANNING_UNIT = U.UNIT_CODE
                                join GlobalPermissions G on P.PLANNING_UNIT = G.Unit_Code and G.User_Id = %s and G.Deleted = 0
                                ORDER BY U.UNIT_NAME """
            cursor.execute(sql_unit,(login_person,))
            unitName = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
            # =============================== [ Ajax for Dropdown Options ] ==========================
            
            if call:= request.GET.get('call'):
                
                if call == 'get_buyer':
                    
                    unit = request.GET.get('unit')

                    sql_buyers = f""" SELECT DISTINCT P.BUYER_NAME as BUYER_CODE,B.BUYER_NAME FROM PPC_ALLOCATE P 
                                            JOIN BUYER_MT B ON P.BUYER_NAME = B.APP_BUYER_CODE  
                                            JOIN APPSDATA.DBO.ORDER_ST_MT S ON P.STYLE_NO COLLATE SQL_Latin1_General_CP1_CI_AS = S.STYLE_NO COLLATE SQL_Latin1_General_CP1_CI_AS
                                            AND P.ORDER_NO COLLATE SQL_Latin1_General_CP1_CI_AS = s.ORDER_NO COLLATE SQL_Latin1_General_CP1_CI_AS
                                            AND S.SHIPPED_STATUS = 'I'
                                            WHERE P.PLANNING_UNIT = '{unit}'
                                            ORDER BY B.BUYER_NAME """
                    cursor.execute(sql_buyers)
                    dropdown_buyers = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    return JsonResponse(dropdown_buyers,safe=False)
                    
               
                if call == 'get_dropdown':
                    
                    unit = request.GET.get('unit')
                    selectedBuyer = request.GET.get('buyer') 
                    selectedStyle = request.GET.get('style')
                    selectedOrder = request.GET.get('order')

                    if selectedBuyer and selectedStyle:
                        
                        dropdown_sqlorder = f""" select DISTINCT ORDER_NO FROM PPC_ALLOCATE WHERE BUYER_NAME = '{selectedBuyer}' 
                                                    AND STYLE_NO = '{selectedStyle}' AND PLANNING_UNIT ='{unit}' """
                        cursor.execute(dropdown_sqlorder)
                        dropdown_OrderNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                           
                           
                        sql_ppc_allocate = f""" SELECT P.ORDER_DATE, P.PLAN_DELIVERY_DATE, P.FILE_HANDOVER_DATE, P.PLANNING_UNIT, U.UNIT_NAME 
                                                    FROM PPC_ALLOCATE P JOIN UNIT U ON P.PLANNING_UNIT = U.UNIT_CODE 
                                                    WHERE P.BUYER_NAME = '{selectedBuyer}' AND P.STYLE_NO = '{selectedStyle}' 
                                                    AND P.ORDER_NO = '{selectedOrder}'  AND P.PLANNING_UNIT ='{unit}' ORDER BY P.PLANNING_UNIT """
                        cursor.execute(sql_ppc_allocate)
                        ppc_allocate = [ [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]]
                        
                        
                        # sql_planQty = f""" SELECT SUM(QTY) AS QTY, PLANNING_UNIT FROM PPC_ALLOCATE WHERE PLANNING_UNIT ='{unit}' 
                        #                         GROUP BY PLANNING_UNIT """
                        sql_planQty = f""" SELECT SUM(QTY) AS QTY, PLANNING_UNIT FROM PPC_ALLOCATE WHERE PLANNING_UNIT ='{unit}' and 
                                                Buyer_Name = '{selectedBuyer}' and Style_No = '{selectedStyle}' and Order_No = '{selectedOrder}' GROUP BY PLANNING_UNIT """
                        cursor.execute(sql_planQty)
                        planQty = [[
                            {cursor.description[i][0]: value for i, value in enumerate(row)}
                            for row in cursor.fetchall()
                        ]]
                        
                        # ============================================ [ Fetch Plan Qty from Production_Mt_Dt ] ====================================
                                    
                        sql_processQty = f""" SELECT *
                                                FROM Production_TNA_Mt AS mt
                                                JOIN Production_TNA_Dt AS dt
                                                ON mt.Tna_id = dt.Tna_id WHERE mt.Buyer_Code = '{selectedBuyer}' AND mt.Style_No = '{selectedStyle}' 
                                                AND mt.Order_No = '{selectedOrder}' AND mt.Unit_Name = '{unit}' """
                        cursor.execute(sql_processQty)
                        processQty =  [
                            {
                                cursor.description[i][0]: value.strftime("%d-%m-%Y") if isinstance(value, (date, datetime)) else value if value is not None else ""
                                for i, value in enumerate(row)
                            }
                            for row in cursor.fetchall()    
                        ]

                        response_data = {
                            "dropdown_OrderNo": dropdown_OrderNo,
                            "ppc_allocate": ppc_allocate,
                            "planQty": planQty,
                            "process_qty": processQty,
                        }
                        
                        return JsonResponse(response_data,safe=False)
                    
                    elif selectedBuyer:
                        
                        # dropdown_sqlstyle = f""" select DISTINCT STYLE_NO FROM PPC_ALLOCATE WHERE BUYER_NAME = '{selectedBuyer}' 
                        #                             AND PLANNING_UNIT ='{unit}'  """
                        dropdown_sqlstyle = f""" Select DISTINCT P.STYLE_NO FROM PPC_ALLOCATE P
                                                    Join appsdata.dbo.order_st_mt O on O.STYLE_NO COLLATE Latin1_General_CI_AS = P.Style_No 
                                                        and O.ORDER_NO COLLATE Latin1_General_CI_AS = P.Order_No and O.SHIPPED_STATUS = 'I'
                                                    WHERE P.BUYER_NAME = '{selectedBuyer}' 
                                                            AND P.PLANNING_UNIT = '{unit}' """
                        cursor.execute(dropdown_sqlstyle)
                        dropdown_styleNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        return JsonResponse(dropdown_styleNo,safe=False)
                    
                    else:
                        return JsonResponse([],safe=False)
            
            # =============================== [ Ajax Ends Here ] =====================================
                    
            sql_holiday = f""" SELECT Holiday_Code, Holiday_Title, Holiday_Date FROM Holiday_Mt """
            cursor.execute(sql_holiday)
            holiday = [
                {
                    cursor.description[i][0]: value.strftime("%d-%m-%Y") if isinstance(value, (date, datetime)) else value if value is not None else ""
                    for i, value in enumerate(row)
                }
                for row in cursor.fetchall()    
            ]
            
            # ======================= [ Process type name fetch query to Add Grid ] ============================
            
            sql_processName = f""" select Seq_No, Process_Type_Name from ProcessType WHERE Process_Type = 'PRODUCTION' AND Seq_No IS NOT NULL AND ACTIVE = 1
                                        ORDER BY Seq_No """
            cursor.execute(sql_processName)
            processsName = [
                            {cursor.description[i][0]: (value.strip() if cursor.description[i][0] == "Process_Type_Name" else value)
                            for i, value in enumerate(row)}
                            for row in cursor.fetchall()
            ]

        # ========================== [ To show the OrderQty, extra %, and extraQty in Inputs ] ================                    
        if call:= request.GET.get('call'):     
            
            if call == 'get_inputData':
                order_No = request.GET.get('orderNo')
                buyer_code = request.GET.get('buyerName')
                styleNo = request.GET.get('StyleNo')

                if order_No and buyer_code and styleNo:
                    
                    with connection.cursor() as cursor:
                    
                        sql_existing = """ Select * from Production_TNA_Mt where Buyer_Code = %s and Style_No = %s and Order_No = %s """
                        cursor.execute(sql_existing, (buyer_code, styleNo, order_No))
                        is_saved = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()
                    
                    
                    with connections['ORACLE'].cursor() as cursor:  
                    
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
                        
                        cursor.close()
                    
                    context = { 'is_saved' : is_saved, 'InputData' : InputData }
                    
                    return JsonResponse(context,safe=False)
                
                else:
                    return JsonResponse([],safe=False) 

        context = {
            "base_rights": request.base_rights,
            "page_name": True,
            "main_buttons": True,
            "unitName": unitName,
            "processName": processsName,
            "processData": json.dumps(processsName),
            "holiday": json.dumps(holiday),
            # "processQty": json.dumps(processQty),
        }
        
        return render(request, "production_tna.html", context)

    def post(self, request):
        
        entry_by = request.session.get('userid')
        
        with connection.cursor() as cursor:
            
            order_date = request.POST.get('order_date')
            delivery_date = request.POST.get('delivery_date')
            extra_percentage = request.POST.get('extra_percentage')
            order_qty = request.POST.get('order_qty')
            extra_qty = request.POST.get('extra_qty')
            order_no = request.POST.get('order_no')
            buyer = request.POST.get('buyer')
            style_no = request.POST.get('style_no')
            unit = request.POST.get('unit')
            handover_date = request.POST.get('handover_date')
            vendor_group = request.POST.get('vendor_group')
            vendor = request.POST.get('vendor')
            unit_name = request.POST.get('unit_name')
            max_plan_qty = request.POST.get('max_plan_qty')
            plan_qty = request.POST.get('plan_qty')
            csrf = request.POST.get('csrfmiddlewaretoken')
            rowCount = int(request.POST.get('row_count'))
            processCount = int(request.POST.get('process_count'))
            
            process_seq_json = request.POST.get('process_seq_json')
            process_seq_dict = json.loads(process_seq_json) if process_seq_json else {}

            data = {
                "order_date": order_date,
                "delivery_date": delivery_date,
                "extra_percentage": extra_percentage,
                "order_qty": order_qty,
                "extra_qty": extra_qty,
                "order_no": order_no,
                "buyer": buyer,
                "style_no": style_no,
                "unit": unit,
                "handover_date": handover_date,
                "vendor_group": vendor_group,
                "vendor": vendor,
                "unit_name": unit_name,
                "max_plan_qty": max_plan_qty,
                "plan_qty": plan_qty,
                "csrf": csrf,
                "rowCount": rowCount,
                "processCount": processCount,
            }
       

            # Convert dates to the correct format (YYYY-MM-DD)
            order_date = datetime.strptime(order_date, '%Y-%m-%d').strftime('%Y-%m-%d') if order_date else None
            delivery_date = datetime.strptime(delivery_date, '%Y-%m-%d').strftime('%Y-%m-%d') if delivery_date else None
            handover_date = datetime.strptime(handover_date, '%Y-%m-%d').strftime('%Y-%m-%d') if handover_date else None

            # ================================ [ Inserting Dropdown Values in Production_TNA_Mt ] ===================================
            # sql_productionMt = """
            #     INSERT INTO Production_TNA_Mt (
            #         Buyer_Code, Style_No, Order_No, Order_Date, Order_Qty, Delivery_Date, 
            #         EX_PER, EX_Qty, File_Handover_Date, Vendor_Group, Vendor, 
            #         Unit_Name, Max_Plan_Qty, Plan_Qty
            #     ) 
            #     VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            # """
            
            sql_productionMt = """
            IF NOT EXISTS (
                SELECT 1 
                FROM Production_TNA_Mt 
                WHERE Buyer_Code = %s AND Style_No = %s AND Order_No = %s AND Unit_Name = %s
            )
            BEGIN
                INSERT INTO Production_TNA_Mt (
                    Buyer_Code, Style_No, Order_No, Order_Date, Order_Qty, Delivery_Date, 
                    EX_PER, EX_Qty, File_Handover_Date, Vendor_Group, Vendor, 
                    Unit_Name, Max_Plan_Qty, Plan_Qty, Entry_by
                ) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            END
            """

            params = [
                buyer, style_no, order_no, unit_name,  # For WHERE condition
                buyer, style_no, order_no, order_date, order_qty, delivery_date, 
                extra_percentage, extra_qty, handover_date, vendor_group, vendor, 
                unit_name, max_plan_qty, plan_qty, entry_by  # For INSERT statement
            ]

            cursor.execute(sql_productionMt, params)

            # ======================= [ Fectching the TnaID for inserting the data into Production_Tna_Dt ] =====================
            sql_tnaId = f""" SELECT Tna_Id FROM Production_TNA_Mt WHERE Buyer_Code = '{buyer}' AND Style_No = '{style_no}' AND Order_No = '{order_no}' AND Unit_Name = '{unit_name}' """
            cursor.execute(sql_tnaId)
            tnaId = cursor.fetchone()[0]
            
            # ===================================== [ Inserting Table Values in Production_TNA_Dt ] ==============================
            delete_dt = """ Delete from Production_TNA_Dt where Tna_Id = %s """
            cursor.execute(delete_dt, (tnaId, ))
            
            for i in range(1, rowCount+1):
                
                dayName = request.POST.get(f'dayName[{i}]')
                dateValue = request.POST.get(f'dateValue[{i}]')
                dateValue = datetime.strptime(dateValue, '%d-%m-%Y').strftime('%Y-%m-%d') if dateValue else None

                for j in range(1, processCount+1):
                    processVal = request.POST.get(f'process[{i}][{j}]')
                    processType = request.POST.get(f'process_type[{i}][{j}]')
                    
                    Process_Seq = process_seq_dict.get(processType, None)
                    
                    if processVal != '0' and processVal != None and processVal != "":

                        sql_insert_dt = """ INSERT INTO Production_TNA_Dt (Tna_Id, Process_Name, Process_Seq, Plan_Date, Plan_Day, Plan_Qty,  Entry_by, Entry_On) 
                                                VALUES (%s, %s, %s, %s, %s, %s, %s, %s) """
                        param = [tnaId, processType, Process_Seq, dateValue, dayName, processVal, entry_by, datetime.now()]
                        
                        cursor.execute(sql_insert_dt, param)
                        
                        sql_insert_dt_log = """ INSERT INTO Production_TNA_Dt_Log (Tna_Id, Process_Name, Process_Seq, Plan_Date, Plan_Day, Plan_Qty,  Entry_by, Entry_On) 
                                                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s) """
                        param = [tnaId, processType, Process_Seq, dateValue, dayName, processVal, entry_by, datetime.now()]

                        cursor.execute(sql_insert_dt_log, param)

            messages.success(request, 'Data Saved Successfully')

            cursor.close()
        return redirect(request.get_full_path())