from django.shortcuts import render, redirect
from django.views import View
from django.db import connections, connection
from collections import defaultdict
from datetime import date, datetime

class PrintProductionPVAView(View):
    def get(self,request):
        
        buyer = request.GET.get('buyer')
        style = request.GET.get('style')
        Order = request.GET.get('Order')
        
        current_date = date.today()

        def parse_date(d):
            if isinstance(d, datetime):
                return d.date()
            elif isinstance(d, date):
                return d
            else:
                return datetime.strptime(str(d), "%Y-%m-%d").date()
        
        with connection.cursor() as cursor:
            
             # ----------------------- [ Buyer Name ] -----------------------------
            sql = """ select buyer_name from Buyer_Mt where App_Buyer_Code = %s """
            cursor.execute(sql,(buyer,))
            buyer_name = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            # ----------------------- [ Comments at footer ] -----------------------------
            sql_comment = """ Select P.*, E.EmpName, B.Buyer_Name from Production_Plan_Comment P
                                    Join Buyer_Mt B on P.Buyer_Code = B.App_Buyer_Code
                                    Join EmployeeDetails E on P.Comment_By = E.EmpCode
                                    where P.Buyer_Code = %s and P.Style_No = %s and P.Order_No = %s """
            cursor.execute(sql_comment, (buyer, style, Order))
            comment_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
            # ----------------------- [ Delv Date ] -----------------------------
            sql_delv = """ select MIN(Plan_Delivery_Date) as Delv_Date, min(File_Handover_Date) AS Handover_Date from PPC_ALLOCATE where Style_No = %s and Order_No = %s """
            cursor.execute(sql_delv,(style, Order))
            delv_date = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
            # ----------------------- [ DateWise Planning of Particular StyleNo, OrderNo Pair of Buyer ] -----------------------------
            sql_1 = """ Select mt.Tna_Id, mt.Buyer_Code, mt.Style_No, mt.Order_No, mt.Order_Date, mt.Order_Qty, mt.Delivery_Date, mt.Unit_Name as Unit_Code,
                            mt.Max_Plan_Qty, mt.Plan_Qty, dt.Plan_Date, dt.Plan_Qty, dt.Process_Name, E.EmpName, mt.Entry_On
                            from Production_TNA_Mt mt 
                            join Production_TNA_Dt dt on mt.Tna_Id = dt.Tna_Id
							join ProcessType P On dt.Process_Name = P.Process_Type_Name and P.Process_Type = 'PRODUCTION' and Active = 1
                            join EmployeeDetails E on mt.Entry_By = E.EmpCode
                            where mt.Buyer_Code = %s and mt.Style_No = %s and mt.Order_No = %s
							Order by dt.Process_Seq -- dt.Plan_Date asc   """
            
            cursor.execute(sql_1,(buyer, style, Order))
            planning_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            # ------------------------------ [ (plan_by & plan_on) for footer ] --------------------------
            plan_by = ''
            plan_on = ''
            
            if planning_data:
                plan_by = [row['EmpName'] for row in planning_data][0]
                plan_on = [row['Entry_On'] for row in planning_data][0]
            
            # ------------------------------ [ Start & End Date of Processes ] --------------------------
            sql_duration = """ select MIN(dt.Plan_Date) AS START_DATE, MAX(dt.Plan_Date) AS END_DATE, dt.Process_Name, P.Seq_No, dt.Process_Seq
                                        from Production_TNA_Mt mt 
                                        join Production_TNA_Dt dt on mt.Tna_Id = dt.Tna_Id
										join ProcessType P On dt.Process_Name = P.Process_Type_Name and P.Process_Type = 'PRODUCTION' and Active = 1
                                        where mt.Buyer_Code = %s and mt.Style_No = %s and mt.Order_No = %s
                                    GROUP BY 
                                        dt.Process_Name, P.Seq_No, dt.Process_Seq
									Order by dt.Process_Seq --- , START_DATE """
                                            
            cursor.execute(sql_duration, (buyer, style, Order))
            process_duration = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
            
        with connections['ORACLE'].cursor() as cursor:

                # ------------------------- [ Total Processed Qty for each ProcessName ] ---------------------------------
                sql_till_cutting = f""" SELECT * FROM (
                                    SELECT C.STYLE_NO,C.ORDER_NO,SUM(QTY) TOTAL_QTY,'CUTTING' AS PROCESS
                                    ,'' AS TYPE
                                    ,U_ID ,'1' AS SNO FROM ACTCUT_MT  C
                                    JOIN ACTCUT_DT D ON C.ACTCUT_NO=D.ACTCUT_NO
                                    WHERE --- TRUNC(ACTCUT_DATE)>='01-JUL-25' AND ACTCUT_DATE<='31-JUL-25' AND
                                    C.STYLE_NO= '{style}' AND C.ORDER_NO = '{Order}'
                                    GROUP BY C.STYLE_NO,C.ORDER_NO,U_ID

                                    UNION

                                    SELECT STYLE_NO,ORDER_NO,SUM(TOTAL_QTY), process AS PROCESS
                                    ,DECODE(RCV_TYPE,'F' ,'FRESH','R','REJECT','T','RETURN','A','ALTER') TYPE
                                    ,u_id,'2' AS SNO FROM PRODUCTION_RECEIPT_MT WHERE  STYLE_NO= '{style}' AND ORDER_NO = '{Order}' AND RCV_TYPE='F'
                                    GROUP BY STYLE_NO,ORDER_NO,PROCESS,RCV_TYPE,U_ID

                                    union
                                    SELECT STYLE_NO,ORDER_NO,SUM(TOTAL_QTY),'FINISHING_RECEIVE' as process
                                    ,DECODE(RCV_TYPE,'F' ,'FRESH','R','REJECT','T','RETURN','A','ALTER') TYPE
                                    ,u_id,'3' AS SNO FROM FINISHING_RECEIPT_MT WHERE STYLE_NO= '{style}' AND ORDER_NO = '{Order}'
                                    GROUP BY STYLE_NO,ORDER_NO,RCV_TYPE,U_ID
                                    ) AAA 
                                    ORDER BY  SNO,STYLE_NO,ORDER_NO """
                                    
                cursor.execute(sql_till_cutting)
                till_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
                # -------------------------- [  ] --------------------------
                oracle = f""" SELECT * FROM (
                                SELECT C.ACTCUT_NO CHALLAN_NO,TRUNC(C.ACTCUT_DATE) CHALLAN_DATE,C.STYLE_NO,C.ORDER_NO,SUM(QTY) TOTAL_QTY,'CUTTING' AS PROCESS
                                ,U_ID ,'1' AS SNO FROM ACTCUT_MT  C
                                JOIN ACTCUT_DT D ON C.ACTCUT_NO=D.ACTCUT_NO
                                WHERE ---(C.STYLE_NO,C.ORDER_NO) IN(SELECT STYLE_NO,ORDER_NO FROM ORDER_ST_MT WHERE BUYER_CODE='MNG' AND SHIPPED_STATUS='I')--='800788KP HUG' 
                                ---C.STYLE_NO='800788KP HUG' AND C.ORDER_NO='ISH/F-38/6'
                                C.STYLE_NO = '{style}' AND C.ORDER_NO = '{Order}'
                                --- AND U_ID='A-113'
                                GROUP BY C.ACTCUT_NO,C.ACTCUT_DATE ,C.STYLE_NO,C.ORDER_NO,U_ID
                            union
                                SELECT RECPT_NO CHALLAN_NO,TRUNC(RCV_DATE) CHALLAN_DATE,STYLE_NO,ORDER_NO,TOTAL_QTY, process 
                                ,u_id,'3' AS SNO FROM PRODUCTION_RECEIPT_MT WHERE  RCV_TYPE='F' AND PROCESS IN('FABRICATION','STITCHING','COMP EMB', 'ADDA WORK', 'RE-CUTTING') 
                                --- AND  STYLE_NO='800788KP HUG' 
                                AND STYLE_NO = '{style}'
                                --- AND U_ID='A-113'
                            union
                                SELECT RECPT_NO CHALLAN_NO,TRUNC(RCV_DATE) CHALLAN_DATE,STYLE_NO,ORDER_NO,TOTAL_QTY, process
                                ,u_id,'3' AS SNO FROM PRODUCTION_RECEIPT_MT WHERE  RCV_TYPE='F' AND PROCESS IN('PACKING') 
                                --- AND STYLE_NO='800788KP HUG' 
                                AND STYLE_NO = '{style}'
                                --- AND U_ID='A-113'
                            union
                                SELECT RECPT_NO CHALLAN_NO,TRUNC(RCV_DATE) CHALLAN_DATE,STYLE_NO,ORDER_NO,TOTAL_QTY,'FINISHING' as process
                                ,u_id,'5' AS SNO FROM FINISHING_RECEIPT_MT WHERE 
                                --- STYLE_NO='800788KP HUG' 
                                STYLE_NO = '{style}' --- AND U_ID='A-113'
                                ) AAA 
                                ORDER BY  SNO,STYLE_NO,ORDER_NO """
                                
                cursor.execute(oracle)
                oracle_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                
                # print('oracle_data : ', oracle_data)
                
                cursor.close()
        
        for row in process_duration:
            for val in till_data:
                if row['Process_Name'] == val['PROCESS']:
                    row['Till_Now'] = val['TOTAL_QTY']
        
            
        # Group planning data
        plan_group = defaultdict(lambda: defaultdict(int))
        
        for row in planning_data:
            proc = row['Process_Name'].upper()
            pdate = parse_date(row['Plan_Date'])
            plan_group[proc][pdate] += row['Plan_Qty']

        # Group actual data
        actual_group = defaultdict(list)
        for row in oracle_data:
            proc = row['PROCESS'].upper()
            adate = parse_date(row['CHALLAN_DATE'])
            actual_group[proc].append({
                'date': adate,
                'qty': row['TOTAL_QTY']
            })
            
        print('plan_group : ', plan_group)

        # Build result for each process and plan date
        # result = []
        
        # for process, plans in plan_group.items():
            
        #     actuals = sorted(actual_group.get(process, []), key=lambda x: x['date'])
        #     used_actuals = set()
        #     prev_date = None

        #     for plan_date in sorted(plans):
        #         plan_qty = plans[plan_date]
        #         actual_qty = 0

        #         for i, item in enumerate(actuals):
        #             if i in used_actuals:
        #                 continue
        #             if prev_date is None and item['date'] <= plan_date:
        #                 actual_qty += item['qty']
        #                 used_actuals.add(i)
        #             elif prev_date and prev_date < item['date'] <= plan_date:
        #                 actual_qty += item['qty']
        #                 used_actuals.add(i)
                    

        #         result.append({
        #             'Process': process,
        #             'Plan_Date': plan_date,
        #             'Plan_Qty': plan_qty,
        #             'Actual_Qty': actual_qty,
        #             'Variance': plan_qty - actual_qty
        #         })

        #         prev_date = plan_date
        
        result = []

        for process, plans in plan_group.items():
            actuals = sorted(actual_group.get(process, []), key=lambda x: x['date'])
            used_actuals = set()
            prev_date = None

            # Step 1: Match actuals to each plan date
            for plan_date in sorted(plans):
                plan_qty = plans[plan_date]
                actual_qty = 0

                for i, item in enumerate(actuals):
                    if i in used_actuals:
                        continue
                    if prev_date is None and item['date'] <= plan_date:
                        actual_qty += item['qty']
                        used_actuals.add(i)
                    elif prev_date and prev_date < item['date'] <= plan_date:
                        actual_qty += item['qty']
                        used_actuals.add(i)

                result.append({
                    'Process': process,
                    'Plan_Date': plan_date,
                    'Plan_Qty': plan_qty,
                    'Actual_Qty': actual_qty,
                    'Variance': plan_qty - actual_qty
                })

                prev_date = plan_date

            # Step 2: Group leftover actuals (after all plan dates) by CHALLAN_DATE
            remaining_actuals_by_date = defaultdict(int)

            for i, item in enumerate(actuals):
                if i not in used_actuals:
                    remaining_actuals_by_date[item['date']] += item['qty']

            # Step 3: Add one row per remaining date
            for challan_date in sorted(remaining_actuals_by_date.keys()):
                result.append({
                    'Process': process,
                    'Plan_Date': challan_date,
                    'Plan_Qty': 0,
                    'Actual_Qty': remaining_actuals_by_date[challan_date],
                    'Variance': 0 - remaining_actuals_by_date[challan_date]
                })

                
        # print('result : ', result)             
        
        final_data = []

        for row in result:
            
            plan_qty = row['Plan_Qty']
            actual_qty = row['Actual_Qty']
            variance = row['Variance']

            is_exists = False
            
            for val in final_data:
                if val['Process'] == row['Process']:
                    # Get last cumulative values
                    if val['details']:
                        last = val['details'][-1]
                        plan_cumm = last['Plan_Cumm'] + plan_qty
                        actual_cumm = last['Actual_Cumm'] + actual_qty
                    else:
                        plan_cumm = plan_qty
                        actual_cumm = actual_qty

                    val['details'].append({
                        'Plan_Date': row['Plan_Date'],
                        'Plan_Qty': plan_qty,
                        'Plan_Cumm': plan_cumm,
                        'Actual_Qty': actual_qty,
                        'Actual_Cumm': actual_cumm,
                        'Variance': actual_cumm - plan_cumm,
                        'Color': 'Green' if actual_cumm - plan_cumm > 0 else 
                                'Red' if actual_cumm - plan_cumm < 0 and row['Plan_Date'] <= current_date else 
                                'Grey'
                    })
                    is_exists = True
                    break

            if not is_exists:
                plan_cumm = plan_qty
                actual_cumm = actual_qty

                final_data.append({
                    'Process': row['Process'],
                    'details': [{
                        'Plan_Date': row['Plan_Date'],
                        'Plan_Qty': plan_qty,
                        'Plan_Cumm': plan_cumm,
                        'Actual_Qty': actual_qty,
                        'Actual_Cumm': actual_cumm,
                        'Variance': actual_cumm - plan_cumm,
                        'Color': 'Green' if actual_cumm - plan_cumm > 0 else 
                                'Red' if actual_cumm - plan_cumm < 0 and row['Plan_Date'] <= current_date else 
                                'Grey'
                    }]
                })

        context = {
            "base_rights" : request.base_rights,
            "buyer_name": buyer_name,
            "finaldata": final_data,
            'Style': style,
            'Order': Order,
            'delv_date': delv_date,
            'process_duration' : process_duration,
            'current_date': current_date,
            'plan_by': plan_by,
            'plan_on': plan_on,
            'comment_data': comment_data
        }

        return render(request,'print_production_pva.html',context)
    
    def post(self,request):
        return redirect()