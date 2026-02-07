from django.views import View
from django.shortcuts import render, redirect
from django.db import connection, connections
from datetime import datetime
from decimal import Decimal
from django.http import JsonResponse
from Database.models import *

class PrintFabricView(View):
    def get(self,request):
        
        Order_no = request.GET.get('Order')
        Style_no = request.GET.get('style')
        buyer_code = request.GET.get('buyer')
        is_process = request.GET.get('is_process')
        
        buyer_name = Buyer_Mt.objects.filter(app_buyer_code=buyer_code).values('buyer_name')
        
        extra_condition = True if is_process in ['P', 'G'] else False

        with connections['ORACLE'].cursor() as cursor:
            
            # sql_oracle = f""" SELECT mt.Po_No, V.Vendor_Name, dt.Item_code, Sum(dt.QUANTITY) as PO_Quantity
            #                         FROM PO_Mt mt
            #                         JOIN PO_Dt dt ON mt.Po_No = dt.Po_No
            #                         JOIN APVendor_Mt V ON mt.Vendor_Code = V.Vendor_Code
            #                         JOIN ITEM_MT I ON dt.item_code = i.item_code """
            
            sql_oracle = f"""  SELECT NVL(mt.Po_No, ' ') Po_No, NVL(V.Vendor_Name, ' ') Vendor_Name, C.ITEM_CODE, NVL(Sum(dt.QUANTITY), 0) as PO_Quantity
                                    FROM  ORDER_REQ C
                                    JOIN ITEM_MT I ON C.ITEM_CODE=I.ITEM_CODE and I.item_group = 'FABRIC' """
                                    
            if extra_condition:
                
                # sql_oracle += f""" and is_raw = '{is_process}' """
                sql_oracle += f""" AND TRIM(I.is_raw) = '{is_process}' """
                
                
            # sql_oracle += f""" and I.item_group = 'FABRIC'
            #                     WHERE mt.PO_STOP = 'N' and dt.Style_No = '{Style_no}'
            #                     AND dt.Order_No = '{Order_no}'
            #                     group by
            #                     mt.Po_No, V.Vendor_Name, dt.Item_code
            #                 """
            
            sql_oracle += f"""  LEFT JOIN PO_Dt dt ON   C.ITEM_CODE=DT.ITEM_CODE AND C.ORDER_NO = DT.ORDER_NO
                                    LEFT JOIN PO_Mt mt ON  mt.Po_No = dt.Po_No AND mt.PO_STOP = 'N'
                                    LEFT JOIN APVendor_Mt V ON mt.Vendor_Code = V.Vendor_Code
                                    WHERE 
                                        C.Style_No = '{Style_no}' AND C.Order_No = '{Order_no}' """
                                        
            
            if is_process == 'E':
                sql_oracle += """ and C.Process_Name IN('EMBROIDERY', 'COMP EMB') """
                
                
            sql_oracle += """  group by mt.Po_No, V.Vendor_Name, C.ITEM_CODE """
                
                                    
            cursor.execute(sql_oracle)
            oracle_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            # ============================ [ Actual Reciving in Apps ] ==========================
            actual_oracle = f""" select dt.STYLE_NO, dt.ORDER_NO ,mt.RCV_DATE ,dt.QTY, dt.ITEM_CODE from Receive_Mt mt 
                                    join RCV_ORD_Dt dt on mt.RCV_NO = dt.RCV_NO 
                                    where mt.REPROCESS = 'N' and dt.STYLE_NO = '{Style_no}' and dt.ORDER_NO = '{Order_no}'
                                    ORDER BY mt.RCV_DATE """
            
            cursor.execute(actual_oracle)
            actual_rcv = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            # print('actual_rcv',actual_rcv)
            
            # ============================ [ Reprocess Fabric Issue  Qty in Apps ] ==========================
            issue_oracle = f"""  select RM.RTN_DATE, RD.Po_No, RD.Item_code, RD.STYLE_NO, RD.ORDER_NO, 
                                        nvl(SUM(Rd.OK_QTY),0)+nvl(SUM(Rd.REJ_QTY),0) as Reprocess_Issue_Qty
                                        from return_ORD_DT RD, RETURN_MT RM 
                                        where  RM.PROCESS='RE-PROCESS' 
                                        AND RD.RTN_NO=RM.RTN_NO AND RD.ORDER_NO='{Order_no}' AND RD.STYLE_NO = '{Style_no}' 
                                        --AND RD.PO_NO=DT.PO_NO)
                                        GROUP BY RD.PO_NO,RD.ITEM_CODE,RD.STYLE_NO,RD.ORDER_NO,RM.RTN_DATE """
                                            
            cursor.execute(issue_oracle)
            reprocess_issue = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]  
                     
            print('reprocess_issue',reprocess_issue)
            
            
            # ============================ [ Reprocess Fabric Rcv Qty in Apps ] ==========================
            reprocess_oracle = f""" select dt.STYLE_NO, dt.ORDER_NO ,mt.RCV_DATE ,dt.QTY, dt.Item_Code, dt.PO_NO from Receive_Mt mt 
                                    join RCV_ORD_Dt dt on mt.RCV_NO = dt.RCV_NO 
                                    where mt.REPROCESS = 'Y' and dt.STYLE_NO = '{Style_no}' and dt.ORDER_NO = '{Order_no}' """
                                            
            cursor.execute(reprocess_oracle)
            reprocess_rcv = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            print('reprocess_rcv',reprocess_rcv)
            

            # greige issue details on clicking the PO No
            if call:= request.GET.get('call'):
                if call == 'get_data':
                    po_no = request.GET.get('PO_NO')
                    order = request.GET.get('OrderNo')
                    style = request.GET.get('StyleNo')

                    sql = f""" SELECT trunc(IM.ISSUE_DATE) as ISSUE_DATE, IM.ISSUE_NO, IM.VENDOR_CODE, V.VENDOR_NAME, 
                                    ID.ITEM_CODE, ID.STYLE_NO, ID.ORDER_NO, ID.QTY 
                                    FROM GREY_ISSUE_ORD_DT ID 
                                    JOIN GREY_ISSUE_MT IM ON ID.ISSUE_NO = IM.ISSUE_NO
                                    JOIN APVENDOR_MT V ON IM.VENDOR_CODE = V.VENDOR_CODE
                                    WHERE ID.PO_NO='{po_no}' AND ID.ORDER_NO='{order}' AND ID.STYLE_NO = '{style}' """
                    
                    cursor.execute(sql)
                    issue_details = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                    return JsonResponse(issue_details,safe=False)
                elif call == 'get_reprocess':
                    
                    context = { 'reprocess_issue': reprocess_issue, 'reprocess_rcv': reprocess_rcv }                

                    return JsonResponse(context,safe=False)
                else:
                    return JsonResponse([],safe=False)
            
            cursor.close()
            
        # ============================== [ Planning Details from KPI ] ============================ 
        with connection.cursor() as cursor:
            
            sql_plan = f""" select mt.Buyer_Code, mt.Style_No, mt.Order_No, mt.Is_Process, dt.Item_Code, dt.Plan_Date, dt.Plan_Qty, E.EmpName, mt.Entry_Date
                                from Fabric_TNA_Mt mt 
                                join Fabric_TNA_Dt dt on mt.Tna_Id = dt.Tna_Id
                                Join EmployeeDetails E on mt.Entry_by = E.EmpCode
                                where mt.Style_No = '{Style_no}' and mt.Order_No = '{Order_no}' and mt.Is_Process = '{is_process}' """
                                
            cursor.execute(sql_plan)
            sql_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
            sql_duration = """ select MIN(dt.Plan_Date) AS START_DATE, MAX(dt.Plan_Date) AS END_DATE, dt.Item_Code as Process_Name
                                        from Fabric_TNA_Mt mt 
                                        join Fabric_TNA_Dt dt on mt.Tna_Id = dt.Tna_Id
                                        where mt.Buyer_Code = %s and mt.Style_No = %s and mt.Order_No = %s 
                                    GROUP BY 
                                        dt.Item_Code
									Order by START_DATE """
                                            
            cursor.execute(sql_duration, (buyer_code, Style_no, Order_no))
            process_duration = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
            sql_comment = """ Select F.*,E.EmpName from Fabric_Plan_Comment F
                                Join EmployeeDetails E on F.Entry_By = E.EmpCode
                                where F.App_Buyer_Code = %s and F.Style_No = %s and F.Order_No = %s and F.Process_Type = %s """
            cursor.execute(sql_comment, (buyer_code, Style_no, Order_no, is_process))
            comment_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            

            # print('sql_data',sql_data)
            cursor.close()
            
        plan_by = ''   
        plan_on = ''   
        
        if sql_data:
            plan_by = [row['EmpName'] for row in sql_data][0]
            plan_on = [row['Entry_Date'] for row in sql_data][0]
           
        # ================ [ Adding the REPROCESS_ISSUE_QTY and REPROCESS_ISSUE_QTY fo the each PO and its ItemCode ] ===============
        if oracle_data:

            for row in oracle_data:
                
                if 'REPROCESS_ISSUE_QTY' not in row or row['REPROCESS_ISSUE_QTY'] is None:
                    row['REPROCESS_ISSUE_QTY'] = 0

                if 'REPROCESS_RCV_QTY' not in row or row['REPROCESS_RCV_QTY'] is None:
                    row['REPROCESS_RCV_QTY'] = 0
                
                if reprocess_issue:
                    for item in reprocess_issue:
                        if row['PO_NO'] == item['PO_NO'] and row['ITEM_CODE'] == item['ITEM_CODE']:
                            row['REPROCESS_ISSUE_QTY'] += item['REPROCESS_ISSUE_QTY'] if item['REPROCESS_ISSUE_QTY'] else 0
                            
                if reprocess_rcv:
                    for val in reprocess_rcv:
                        if row['ITEM_CODE'] == val['ITEM_CODE'] and row['PO_NO'] == val['PO_NO']:
                            row['REPROCESS_RCV_QTY'] += val['QTY'] if val['QTY'] else 0
                                    
        result = []
        
        if oracle_data and sql_data:
            print('if oracle_data and sql_data')
            # Step 1: Combine PO data by ITEM_CODE
            
            for row in oracle_data:
                is_exists = False
                for item in result:
                    if item['ITEM_CODE'] == row['ITEM_CODE']:
                        item['POs'].append({
                            'PO_NO': row['PO_NO'],
                            'VENDOR_NAME': row['VENDOR_NAME'],
                            'PO_QUANTITY': float(row['PO_QUANTITY']) if row['PO_QUANTITY'] is not None else 0,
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
                            'PO_QUANTITY': float(row['PO_QUANTITY']) if row['PO_QUANTITY'] is not None else 0,
                            'REPROCESS_ISSUE_QTY': row['REPROCESS_ISSUE_QTY'],
                            'REPROCESS_RCV_QTY': row['REPROCESS_RCV_QTY'],
                        }],
                        'Plans': []
                    })

            # Step 2: Attach all Plan data
            for plan in sql_data:
                for val in result:
                    if val['ITEM_CODE'] == plan['Item_Code']:
                        val['Plans'].append({
                            'Plan_Date': plan['Plan_Date'],
                            'Plan_Qty': plan['Plan_Qty'],
                        })

            # Step 3: Merge actual received data within each plan period
            # if actual_rcv:
            #     for val in result:
            #         # Sort plans by Plan_Date
            #         val['Plans'].sort(key=lambda x: x['Plan_Date'])

            #         for i, plan in enumerate(val['Plans']):
            #             plan_start = val['Plans'][i - 1]['Plan_Date'] if i > 0 else None
            #             plan_end = plan['Plan_Date']

            #             qty_total = 0.0
            #             actual_date = None

            #             for rcv in actual_rcv:
            #                 if rcv['ITEM_CODE'] == val['ITEM_CODE']:
            #                     rcv_date = rcv['RCV_DATE'].date()
            #                     if (plan_start is None and rcv_date <= plan_end) or \
            #                     (plan_start is not None and plan_start < rcv_date <= plan_end):
            #                         qty_total += float(rcv['QTY'])
            #                         actual_date = rcv['RCV_DATE']

            #             plan['Qty'] = qty_total
            #             plan['Actual_Date'] = actual_date

            # Step 3: Merge actual received data within each plan period
            if actual_rcv:
                for val in result:
                    # Sort plans by Plan_Date
                    val['Plans'].sort(key=lambda x: x['Plan_Date'])

                    # Step 1: Merge receipts into existing plan periods
                    for i, plan in enumerate(val['Plans']):
                        plan_start = val['Plans'][i - 1]['Plan_Date'] if i > 0 else None
                        plan_end = plan['Plan_Date']

                        qty_total = 0.0
                        actual_date = None

                        for rcv in actual_rcv:
                            if rcv['ITEM_CODE'] == val['ITEM_CODE']:
                                rcv_date = rcv['RCV_DATE'].date()

                                if (plan_start is None and rcv_date <= plan_end) or \
                                (plan_start is not None and plan_start < rcv_date <= plan_end):
                                    qty_total += float(rcv['QTY'])
                                    actual_date = rcv['RCV_DATE']

                        plan['Qty'] = qty_total
                        plan['Actual_Date'] = actual_date

                    # Step 2: Handle receipts after the last plan
                    if val['Plans']:
                        last_plan_date = val['Plans'][-1]['Plan_Date']

                        for rcv in actual_rcv:
                            if rcv['ITEM_CODE'] == val['ITEM_CODE']:
                                rcv_date = rcv['RCV_DATE'].date()
                                if rcv_date > last_plan_date:
                                    val['Plans'].append({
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
                variance_percentage = (variance / plan_qty_cumm * 100) if plan_qty_cumm > 0 else 0
                item['Variance'] = variance
                item['Variance_Percentage'] = variance_percentage
                item['Cummulated_Plan'] = plan_qty_cumm  # Store Cummulated_Plan in the plan
                item['Cummulated_Rcv'] = actual_qty_cumm
                    

        context = {
            'finaldata': result,
            "buyer_name": buyer_name,
            "plan_by": plan_by,
            "plan_on": plan_on,
            'comment_data' : comment_data,
            'process_duration' : process_duration,
        }
        
        return render(request,'print_fabric.html',context)
    
    def post(self,request):
        return redirect('')