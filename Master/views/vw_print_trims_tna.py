from django.views import View
from django.shortcuts import render, redirect
from django.db import connection, connections
from datetime import datetime
from decimal import Decimal
from django.http import JsonResponse
from Database.models import *

class PrintTrimsView(View):
    
    def get(self,request):
        
        Order_no = request.GET.get('Order')
        Style_no = request.GET.get('style')
        buyer_code = request.GET.get('buyer')
        is_process = request.GET.get('is_process')
        
        buyer_name = Buyer_Mt.objects.filter(app_buyer_code=buyer_code).values('buyer_name')
        
        with connections['ORACLE'].cursor() as cursor:
            
            sql_oracle = """ SELECT NVL(mt.Po_No, ' ') Po_No, NVL(V.Vendor_Name, ' ') Vendor_Name, C.SUB_DESCRIPTION as ITEM_CODE, NVL(Sum(dt.QUANTITY), 0) as PO_Quantity
                                FROM ORDER_REQ C
                                JOIN ITEM_MT I ON C.SUB_DESCRIPTION=I.ITEM_CODE and I.item_group  in( 'LACE','BUTTON','HANGER LOOP')
                                LEFT JOIN PO_Dt dt ON   C.SUB_DESCRIPTION=DT.ITEM_CODE AND C.ORDER_NO = DT.ORDER_NO
                                LEFT JOIN PO_Mt mt ON  mt.Po_No = dt.Po_No AND mt.PO_STOP = 'N'
                                LEFT JOIN APVendor_Mt V ON mt.Vendor_Code = V.Vendor_Code
                                
                                WHERE 
                                    C.Style_No = %s AND C.Order_No = %s
                                group by 
                                    mt.Po_No, V.Vendor_Name, C.SUB_DESCRIPTION """
                                    
            cursor.execute(sql_oracle, (Style_no, Order_no))
            oracle_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
            # ============================ [ Actual Reciving in Apps ] ==========================
            actual_oracle = f""" select dt.STYLE_NO, dt.ORDER_NO ,mt.RCV_DATE ,dt.QTY, dt.ITEM_CODE from Receive_Mt mt 
                                    join RCV_ORD_Dt dt on mt.RCV_NO = dt.RCV_NO 
                                    where mt.REPROCESS = 'N' and dt.STYLE_NO = '{Style_no}' and dt.ORDER_NO = '{Order_no}'
                                    ORDER BY mt.RCV_DATE """
            
            cursor.execute(actual_oracle)
            actual_rcv = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
            if call:= request.GET.get('call'):
                if call == 'get_data':
                    
                    po_no = request.GET.get('PO_NO')
                    order = request.GET.get('OrderNo')
                    style = request.GET.get('StyleNo')

                    sql = """ SELECT trunc(IM.ISSUE_DATE) as ISSUE_DATE, IM.ISSUE_NO, IM.VENDOR_CODE, V.VENDOR_NAME, 
                                    ID.ITEM_CODE, ID.STYLE_NO, ID.ORDER_NO, ID.QTY 
                                    FROM GREY_ISSUE_ORD_DT ID 
                                    JOIN GREY_ISSUE_MT IM ON ID.ISSUE_NO = IM.ISSUE_NO
                                    JOIN APVENDOR_MT V ON IM.VENDOR_CODE = V.VENDOR_CODE
                                    WHERE ID.PO_NO = %s AND ID.ORDER_NO = %s AND ID.STYLE_NO = %s """
                    
                    cursor.execute(sql, (po_no, order, style))
                    issue_details = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    return JsonResponse(issue_details,safe=False)
                
                else:
                    return JsonResponse([],safe=False)
            
            cursor.close()
                                 
            # ============================== [ Planning Details from KPI ] ============================ 
            with connection.cursor() as cursor:
                
                sql_plan = f""" select mt.Buyer_Code, mt.Style_No, mt.Order_No, mt.Trims_Type as Is_Process, dt.Item_Code, dt.Plan_Date, dt.Plan_Qty, E.EmpName, mt.Entry_Date
                                    from Trims_TNA_Mt mt 
                                    join Trims_TNA_Dt dt on mt.Tna_Id = dt.Tna_Id
                                    Join EmployeeDetails E on mt.Entry_by = E.EmpCode
                                    where mt.Style_No = '{Style_no}' and mt.Order_No = '{Order_no}' """
                                    
                cursor.execute(sql_plan)
                sql_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                                    
                cursor.close()
                
            plan_by = ''
            plan_on = ''
                
            if sql_data:
                plan_by = [row['EmpName'] for row in sql_data][0]
                plan_on = [row['Entry_Date'] for row in sql_data][0]
                
            if oracle_data:

                for row in oracle_data:
                    
                    if 'REPROCESS_ISSUE_QTY' not in row or row['REPROCESS_ISSUE_QTY'] is None:
                        row['REPROCESS_ISSUE_QTY'] = 0

                    if 'REPROCESS_RCV_QTY' not in row or row['REPROCESS_RCV_QTY'] is None:
                        row['REPROCESS_RCV_QTY'] = 0
                
                
            result = []
        
            if oracle_data and sql_data:
                # Step 0: Collect all ITEM_CODEs from oracle_data and sql_data
                item_codes = set()

                if oracle_data:
                    item_codes.update(row['ITEM_CODE'] for row in oracle_data)

                if sql_data:
                    item_codes.update(row['Item_Code'] for row in sql_data)

                # 🔄 We still do NOT include item codes from actual_rcv that don't exist in oracle_data or sql_data
                # as per your request (only include ones from oracle_data or sql_data)

                # Step 1: Initialize result
                result = []
                for code in item_codes:
                    result.append({
                        'ITEM_CODE': code,
                        'POs': [],
                        'Plans': []  # We will include actual received data here even if no Plan exists
                    })

                # Step 2: Add PO data
                if oracle_data:
                    for row in oracle_data:
                        for item in result:
                            if item['ITEM_CODE'] == row['ITEM_CODE']:
                                item['POs'].append({
                                    'PO_NO': row['PO_NO'],
                                    'VENDOR_NAME': row['VENDOR_NAME'],
                                    'PO_QUANTITY': float(row['PO_QUANTITY']) if row['PO_QUANTITY'] is not None else 0,
                                    'REPROCESS_ISSUE_QTY': row['REPROCESS_ISSUE_QTY'],
                                    'REPROCESS_RCV_QTY': row['REPROCESS_RCV_QTY'],
                                })
                                break

                # Step 3: Add Plan data
                if sql_data:
                    for plan in sql_data:
                        for item in result:
                            if item['ITEM_CODE'] == plan['Item_Code']:
                                item['Plans'].append({
                                    'Plan_Date': plan['Plan_Date'],
                                    'Plan_Qty': plan['Plan_Qty'],
                                    'Qty': 0,  # Will be filled by actual_rcv
                                    'Actual_Date': None
                                })
                                break

                # Step 4: Merge actual received data
                if actual_rcv:
                    for item in result:
                        # 🔹 Sort plans by date
                        item['Plans'].sort(key=lambda x: x['Plan_Date'])

                        used_rcv_indices = set()  # Track used actuals so we don't double-count

                        # Step 4.1: Merge into plan periods if any plans exist
                        for i, plan in enumerate(item['Plans']):
                            plan_start = item['Plans'][i - 1]['Plan_Date'] if i > 0 else None
                            plan_end = plan['Plan_Date']

                            qty_total = 0.0
                            actual_date = None

                            for idx, rcv in enumerate(actual_rcv):
                                if rcv['ITEM_CODE'] == item['ITEM_CODE'] and idx not in used_rcv_indices:
                                    rcv_date = rcv['RCV_DATE'].date()
                                    if (plan_start is None and rcv_date <= plan_end) or \
                                    (plan_start is not None and plan_start < rcv_date <= plan_end):
                                        qty_total += float(rcv['QTY'])
                                        actual_date = rcv['RCV_DATE']
                                        used_rcv_indices.add(idx)

                            plan['Qty'] = qty_total
                            plan['Actual_Date'] = actual_date

                        # Step 4.2: If there are no plans, or leftover receipts after last plan
                        leftover_rcvs = [
                            rcv for idx, rcv in enumerate(actual_rcv)
                            if rcv['ITEM_CODE'] == item['ITEM_CODE'] and idx not in used_rcv_indices
                        ]

                        for rcv in leftover_rcvs:
                            item['Plans'].append({
                                'Plan_Date': None,
                                'Plan_Qty': 0,
                                'Qty': float(rcv['QTY']),
                                'Actual_Date': rcv['RCV_DATE']
                            })

            elif oracle_data and not sql_data:
                print('oracle_data and not sql_data')
                for row in oracle_data:
                    is_exists = False

                    for item in result:
                        if item['ITEM_CODE'] == row['ITEM_CODE']:
                            item['POs'].append({
                                'PO_NO': row['PO_NO'],
                                'VENDOR_NAME': row['VENDOR_NAME'],
                                'PO_QUANTITY': row['PO_QUANTITY'],
                                'REPROCESS_ISSUE_QTY': row['REPROCESS_ISSUE_QTY'],
                                'REPROCESS_RCV_QTY': row['REPROCESS_RCV_QTY'],
                            })
                            is_exists = True
                            break

                    if not is_exists:
                        result.append({
                            'ITEM_CODE': row['ITEM_CODE'],
                            'POs': [{
                                'PO_NO': row['PO_NO'],
                                'VENDOR_NAME': row['VENDOR_NAME'],
                                'PO_QUANTITY': row['PO_QUANTITY'],
                                'REPROCESS_ISSUE_QTY': row['REPROCESS_ISSUE_QTY'],
                                'REPROCESS_RCV_QTY': row['REPROCESS_RCV_QTY'],
                            }],
                            'Plans': []
                        })
                        
                if actual_rcv:
                    for rcv in actual_rcv:
                        is_same = False
                        for val in result:
                            if val['ITEM_CODE'] == rcv['ITEM_CODE']:
                                val['Plans'].append({ 'Plan_Date': None, 'Plan_Qty': None, 'Actual_Date': rcv['RCV_DATE'], 'Qty': rcv['QTY'] })
                                break
                        
                            
            elif not oracle_data and sql_data:
                print('not oracle_data and sql_data')
                for row in sql_data:
                    is_exists = False

                    for item in result:
                        if item['ITEM_CODE'] == row['Item_Code']:
                            item['Plans'].append({
                                'Plan_Date': row['Plan_Date'],
                                'Plan_Qty': row['Plan_Qty'],
                                'Actual_Date': None,
                                'Qty': None
                            })
                            is_exists = True
                            break

                    if not is_exists:
                        result.append({
                            'ITEM_CODE': row['Item_Code'],
                            'POs': [{
                                'PO_NO': 'No PO Details',
                                'VENDOR_NAME': 'No Vendor Name',
                                'PO_QUANTITY': 'No Qty Exists',
                                'REPROCESS_ISSUE_QTY': 0,
                                'REPROCESS_RCV_QTY': 0,
                            }],
                            'Plans': [{
                                'Plan_Date': row['Plan_Date'],
                                'Plan_Qty': row['Plan_Qty'],
                                'Actual_Date': None,
                                'Qty': None
                            }]
                        })
                        
            # Calculating variance, variance_percentage , Cumm(Rcv & plan)
            for row in result:
                plan_qty_cumm = 0
                actual_qty_cumm = 0
                for item in row['Plans']:
                    # print('00',item)
                    if item['Plan_Date'] and item['Plan_Qty']:
                        plan_qty_cumm += item['Plan_Qty']
                    # if item['Actual_Date'] and item['Qty']:
                    if item.get('Actual_Date') and item.get('Qty'):
                        actual_qty_cumm += item['Qty']
                        
                    # Calculate variance and variance percentage
                    variance = float(actual_qty_cumm) - float(plan_qty_cumm)
                    # variance_percentage = (variance / plan_qty_cumm * 100) if plan_qty_cumm > 0 else 0
                    variance_percentage = (float(variance) / float(plan_qty_cumm) * 100) if plan_qty_cumm > 0 else 0
                    item['Variance'] = variance
                    item['Variance_Percentage'] = variance_percentage
                    item['Cummulated_Plan'] = plan_qty_cumm  # Store Cummulated_Plan in the plan
                    item['Cummulated_Rcv'] = actual_qty_cumm
        
        context = {
            'base_rights': request.base_rights,
            'finaldata': result,
            "buyer_name": buyer_name,
            "plan_by": plan_by,
            "plan_on": plan_on,
            # 'comment_data' : comment_data
        }
        
        return render(request,'print_trims_tna.html', context)