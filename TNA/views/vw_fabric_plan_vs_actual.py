from django.shortcuts import render,redirect
from django.views import View
from django.db import connection, connections
from django.http import JsonResponse
from Database.models import *
from django.db.models import F
import pandas as pd
from datetime import datetime, timedelta

class FabricPlanVsActualView(View):
    def get(self,request):
        
        today = datetime.today()
        
        if today.month < 4:
            start_year = today.year - 1
        else:
            start_year = today.year

        from_date = request.GET.get('from_date') or datetime(start_year, 4, 1).date()
        to_date = request.GET.get('to_date') or datetime.now().date()
        buyer_code = request.GET.get('buyer')
        
                
        dropdown_buyers = GlobalPermissions.objects.filter(deleted = False, perm_type = "Buyer", 
                                user_id = request.session.get('userid')).values(app_buyer_code = F("buyer_code__app_buyer_code"),
                                    buyer_name =F("buyer_code__buyer_name")).order_by('buyer_name')
        
        
        # --------------------------------- [ For Comments Rights ] ------------------------------
        comment = GlobalPermissions.objects.filter(deleted = False,menu_code = 'MU0078').values('perm_code__perm_name')
        has_rights = [row['perm_code__perm_name'] for row in comment]
        
        
        with connection.cursor() as cursor:
            
            if call:= request.GET.get('call'):
                
                if call == 'get_comments':
                    
                    SelectedBuyer = request.GET.get('buyer_code') 
                    SelectedStyle = request.GET.get('style') 
                    SelectedOrder = request.GET.get('order')
                    SelectedProcess = '' if request.GET.get('process_type') == 'None' else request.GET.get('process_type')
                    
                    if SelectedBuyer and SelectedStyle and SelectedOrder:
                        
                        sql_comments = """ select f.App_Buyer_Code, b.Buyer_Name, f.Process_Type, f.Style_No, f.Order_No, CAST(f.Entry_On AS DATE) AS Entry_Date, f.Entry_By, e.EmpName ,f.Comment 
                                                from Fabric_Plan_Comment f 
                                                join Buyer_Mt b on f.App_Buyer_Code = b.App_Buyer_Code
                                                join EmployeeDetails e on f.Entry_By = e.EmpCode
                                                where f.Process_Type = %s AND f.App_Buyer_Code = %s AND f.Style_No = %s  AND f.Order_No = %s """
                                                
                        cursor.execute(sql_comments,[SelectedProcess,SelectedBuyer,SelectedStyle,SelectedOrder])
                        comments = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(comments,safe=False)
                    
            # ---------------------------- [ MAIN Report Data ] ---------------------------------------
            sql = f""" 	select distinct mt.Is_Process as IS_RAW, s.BUYER_CODE ,mt.Tna_Id ,f.Comment, b.Buyer_Name, s.STYLE_NO, s.ORDER_NO, S.Order_Date as Order_Rcv_Date, S.DELIVERY_DATE
                            --- merchant_name, p.Fab_Qlty
                            ,MIN(p.Plan_Delivery_Date) as Plan_Delivery_Date
                            ,MIN(dt.Plan_Date) as Plan_Start_Date
                            ,MAX(dt.Plan_Date) as Plan_End_Date    
                                                    
                            ,(select Sum(dt.Plan_Qty) from Fabric_TNA_Mt mt2 join Fabric_TNA_Dt dt on mt2.Tna_Id = dt.Tna_Id where mt2.Is_Process = mt.Is_Process and mt2.Tna_Id = mt.Tna_Id) as Plan_Qty
                            ,(select top 1 u.Unit_Name from PPC_ALLOCATE p join Unit u on p.Planning_Unit = u.Unit_Code WHERE s.Order_No = p.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS and s.Style_No = p.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS) as Allocate_Unit
                            ,(select top 1 p.File_Handover_Date from PPC_ALLOCATE p join Fabric_TNA_Mt mt on p.Order_No = mt.Order_No and p.Style_No = mt.Style_No) as Handover_Date
                            ,(SELECT isnull(SUM(o.ADJ_QUANTITY),0) FROM appsdata.dbo.ORDER_DT o WHERE  S.Order_no = o.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS AND S.Style_No = o.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS) as Order_Qty
                                
                            ,CASE WHEN 
                                    mt.Is_Process IS NULL THEN 1 ELSE 0 END AS Is_Process_Sort

                            from appsdata.dbo.order_st_mt s
                            
                                left join  Fabric_TNA_Mt mt on mt.style_no = s.style_no COLLATE SQL_Latin1_General_CP1_CI_AS and mt.order_no = s.order_no COLLATE SQL_Latin1_General_CP1_CI_AS AND mt.Is_Process <> 'E'
                                left join Fabric_TNA_Dt dt on mt.Tna_Id = dt.Tna_Id  
                                left join Buyer_Mt b on S.Buyer_Code = b.App_Buyer_Code  COLLATE SQL_Latin1_General_CP1_CI_AS                         
                                left join PPC_ALLOCATE p on s.Order_No = p.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS and s.order_no=p.order_no COLLATE SQL_Latin1_General_CP1_CI_AS                   
                                OUTER APPLY (
									SELECT TOP 1 Comment
									FROM Fabric_Plan_Comment fpc
									WHERE fpc.Order_No = s.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS
									  AND fpc.Style_No = s.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS AND fpc.Process_Type =Isnull(mt.Is_Process, '')
									ORDER BY fpc.Id DESC -- adjust based on your actual date column
								) f
                                        
                            where 
                                S.Buyer_Code = '{buyer_code}' and s.BUYER_CODE <> 'DUMMY' and s.SHIPPED_STATUS = 'I' 
                                AND S.ORDER_DATE >= CAST('{from_date}' AS DATE)
                                AND S.ORDER_DATE <= CAST('{to_date}' AS DATE)
                                
                            group by 
                                mt.Buyer_Code, b.Buyer_Name, s.BUYER_CODE, s.Style_No, s.Order_No, mt.Is_Process, S.Order_Date, mt.Tna_Id ,S.DELIVERY_DATE, f.Comment
                                ---p.Fab_Qlty
                            order by
                                Is_Process_Sort, s.Order_No, mt.Is_Process, mt.Tna_Id desc 
                            """
            
            cursor.execute(sql)
            data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            order_no_list = list({row['ORDER_NO'] for row in data})  # Using a set comprehension for uniqueness
            order_no_str = ", ".join(f"'{o}'" for o in order_no_list)
        
                
            with connections['ORACLE'].cursor() as cursor:
                
                if data:
                    
                    # ---------------------------- [ Actual Qty ] ----------------------------
                    sql_rcv = f""" SELECT RD.ORDER_NO, I.IS_RAW, SUM(RD.QTY) AS QTY
                                            FROM RECEIVE_MT R
                                            JOIN RCV_ORD_DT RD ON R.RCV_NO = RD.RCV_NO
                                            JOIN ORDER_REQ O ON RD.ORDER_NO = O.ORDER_NO AND O.ITEM_GROUP = 'FABRIC' AND O.ITEM_CODE = RD.ITEM_CODE
                                            JOIN ITEM_MT I ON I.ITEM_CODE = RD.ITEM_CODE
                                            WHERE
                                                RD.ORDER_NO IN ({order_no_str}) AND TO_CHAR(R.RCV_DATE, 'YYYY-MM-DD') <= '{to_date}'
                                            GROUP BY
                                                RD.ORDER_NO, I.IS_RAW """
                                                
                    cursor.execute(sql_rcv)
                    QTY = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                                    
                                    
                    # ---------------------------- [ Return Qty ] ----------------------------
                    sql_rtn = f""" select ( SUM(RD.OK_QTY) + SUM(RD.REJ_QTY) + SUM(RD.DISP_QTY) ) RETURN_QTY, IS_RAW, RD.ORDER_NO
                                            from RETURN_ORD_DT RD  
                                            JOIN RETURN_MT RM ON RD.RTN_NO = RM.RTN_NO 
                                            JOIN ORDER_REQ O ON O.ORDER_NO = RD.ORDER_NO AND O.ITEM_CODE = RD.ITEM_CODE AND O.ITEM_GROUP ='FABRIC' 
                                            JOIN ITEM_MT I ON I.ITEM_CODE = RD.ITEM_CODE 
                                            where 
                                                RD.ORDER_NO IN ({order_no_str}) AND TO_CHAR(RM.RTN_DATE,'YYYY-MM-DD') <= '{to_date}'
                                            GROUP BY 
                                                IS_RAW, RD.ORDER_NO """
                                                
                    cursor.execute(sql_rtn)
                    RETURN_QTY = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                                    

                    # ---------------------------- [ Required Qty ] ----------------------------
                    sql_required = f""" SELECT SUM(O.REQ_QUANTITY) as REQ_QUANTITY, M.IS_RAW, O.ORDER_NO
                                            FROM Order_REQ  O
                                            JOIN ITEM_MT M ON O.ITEM_CODE = M.ITEM_CODE
                                            WHERE
                                                O.ORDER_NO IN ({order_no_str}) AND O.ITEM_GROUP ='FABRIC'
                                            GROUP BY 
                                                M.IS_RAW, O.ORDER_NO """
                                                
                    cursor.execute(sql_required)
                    REQ_QUANTITY = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                    
                    # ---------------------------- [ Fabric Qlty ] -------------------------------
                    sql_item = f""" Select REPLACE(WM_CONCAT(DISTINCT I.item_subgroup), '60,S CAMBRIC', '60S CAMBRIC') as Fab_Qlty, MD.ORDER_NO 
                                            from item_mt  I
                                            JOIN MERCH_ORDER_COLOR_DT MD ON I.ITEM_CODE = MD.ITEM_CODE 
                                                and MD.order_no IN ({order_no_str})
                                            GROUP BY MD.ORDER_NO """
                    cursor.execute(sql_item)
                    fab_qlty = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                    
                    # ---------------------------- [ Fabric Qlty ] -------------------------------
                    sql_po = f""" Select DISTINCT PO_NO, ORDER_NO ---, STYLE_NO
                                    from po_dt 
                                    where item_code in(select item_code from item_mt where item_group='FABRIC')
                                        and order_no IN ({order_no_str})  """
                    cursor.execute(sql_po)
                    po_details = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                    
                    # ---------------------------- [ StyleWise Color ] ------------------------------
                    sql_color = f"""
                                    SELECT DISTINCT A.ORDER_NO, A.order_color AS COLOR_COMBO
                                    FROM MERCH_ORDER_COLOR_SIZE_AVG_DT A
                                    JOIN ORDER_ST_MT S ON A.STYLE_NO = S.STYLE_NO AND A.ORDER_NO = S.ORDER_NO
                                    WHERE A.ORDER_NO IN ({order_no_str})
                                """
                                            
                    cursor.execute(sql_color)
                    StyleWise_Color = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                    cursor.close()
                
                         
        if data:
            
            for row in QTY:
                row['Actual_Qty'] = row['QTY']
                
                for val in RETURN_QTY:    
                    if row['ORDER_NO'] == val['ORDER_NO'] and row['IS_RAW'] == val['IS_RAW']:
                        
                        row['Actual_Qty'] = row['QTY'] - val['RETURN_QTY']
            
            df_data = pd.DataFrame(data)      
            
            if fab_qlty:
                
                df_fabQlty = pd.DataFrame(fab_qlty)
                df_data = df_data.merge(df_fabQlty, on=['ORDER_NO'], how='left')
            
            
            
            if po_details:
                
                df_po = pd.DataFrame(po_details)
                
                # Group by ORDER_NO and join colors as comma-separated strings
                df_po_grouped = df_po.groupby('ORDER_NO')['PO_NO'].apply(lambda x: '|'.join(x.astype(str))).reset_index()
                df_data = df_data.merge(df_po_grouped, on='ORDER_NO', how='left')
                
                
                
            if StyleWise_Color:
                
                df_color = pd.DataFrame(StyleWise_Color)
                
                # Group by ORDER_NO and join colors as comma-separated strings
                df_color_grouped = df_color.groupby('ORDER_NO')['COLOR_COMBO'].apply(lambda x: '|'.join(x.astype(str))).reset_index()    
                df_data = df_data.merge(df_color_grouped, on='ORDER_NO', how='left')
                
            
            if QTY:
                
                df_qty = pd.DataFrame(QTY)
                
                # Find all ORDER_NO in df_data that have IS_RAW (not null)
                order_with_is_raw = df_data[df_data['IS_RAW'].notna()]['ORDER_NO'].unique()
                
                # Split df_data into two: those with IS_RAW and those without
                df_with_is_raw = df_data[df_data['ORDER_NO'].isin(order_with_is_raw) & df_data['IS_RAW'].notna()]
                df_without_is_raw = df_data[~df_data['ORDER_NO'].isin(order_with_is_raw) | df_data['IS_RAW'].isna()]
                
                # For df_with_is_raw, merge on both ORDER_NO and IS_RAW (detailed merge)
                df_with_is_raw = df_with_is_raw.merge(df_qty, on=['ORDER_NO', 'IS_RAW'], how='left')
                
                # For df_without_is_raw, aggregate QTY by ORDER_NO (sum) and merge only on ORDER_NO
                df_qty_sum = df_qty.groupby('ORDER_NO', as_index=False)['Actual_Qty'].sum()
                df_without_is_raw = df_without_is_raw.merge(df_qty_sum, on='ORDER_NO', how='left')
                
                # Combine both parts back
                df_data = pd.concat([df_with_is_raw, df_without_is_raw], ignore_index=True)

                df_data = df_data.fillna(0)

            if REQ_QUANTITY:
                
                df_req = pd.DataFrame(REQ_QUANTITY)
                
                # Find all ORDER_NO in df_data that have IS_RAW (not null)
                order_with_is_raw = df_data[df_data['IS_RAW'].notna()]['ORDER_NO'].unique()
                
                # Split df_data into two: those with IS_RAW and those without
                df_with_is_raw = df_data[df_data['ORDER_NO'].isin(order_with_is_raw) & df_data['IS_RAW'].notna()]
                df_without_is_raw = df_data[~df_data['ORDER_NO'].isin(order_with_is_raw) | df_data['IS_RAW'].isna()]
                
                # For df_with_is_raw, merge on both ORDER_NO and IS_RAW (detailed merge)
                df_with_is_raw = df_with_is_raw.merge(df_req, on=['ORDER_NO', 'IS_RAW'], how='left')
                
                # For df_without_is_raw, aggregate QTY by ORDER_NO (sum) and merge only on ORDER_NO
                df_req_sum = df_req.groupby('ORDER_NO', as_index=False)['REQ_QUANTITY'].sum()
                df_without_is_raw = df_without_is_raw.merge(df_req_sum, on='ORDER_NO', how='left')
                
                # Combine both parts back
                df_data = pd.concat([df_with_is_raw, df_without_is_raw], ignore_index=True)

                df_data = df_data.fillna(0)
                
            data = df_data.to_dict(orient='records')  
        

            def calculate_variance(plan_qty, actual_qty):
                try:
                    plan_qty = float(plan_qty) if plan_qty else 0
                    actual_qty = float(actual_qty) if actual_qty else 0
                except (TypeError, ValueError):
                    return 0, 0
                if plan_qty == 0:
                    return 0, 0
                variance = abs(actual_qty - plan_qty)
                variance_percentage = round((variance / plan_qty) * 100, 2)
                return variance, variance_percentage

            previous_order = None

            for row in data:
                qty = row.get('Actual_Qty', 0) or 0
                return_qty = row.get('RETURN_QTY', 0) or 0
                plan_qty = row.get('Plan_Qty', 0) or 0  # Make sure you have this field

                actual_qty = qty - return_qty

                variance, variance_percentage = calculate_variance(plan_qty, actual_qty)

                # row['Actual_Qty'] = actual_qty
                row['Variance'] = variance
                row['Variance_Percentage'] = variance_percentage

                row['outline'] = (row.get('ORDER_NO') != previous_order)
                previous_order = row.get('ORDER_NO')
                        
        search_indices = list(range(30))
        
        context = {
            'data':data,
            'rights': has_rights,
            'search_indices': search_indices,
            'dropdown_buyers':dropdown_buyers,
            'main_buttons': True,
            "base_rights" : request.base_rights,
            'from_date': from_date,
            'to_date': to_date,
        }

        return render(request,'fabric_plan_vs_actual.html',context)
    
    def post(self, request):
        
        buyer = request.POST.get('buyer_code')
        style = request.POST.get('style')
        order = request.POST.get('order')
        # process_type = 'G' if request.POST.get('process_type') == 'Greige' else 'P'
        
        if request.POST.get('process_type') == 'Greige':
            process_type = 'G'
        elif request.POST.get('process_type') == 'Process':
            process_type = 'P'
        else:
            process_type = ''
    
        comment_dept = request.POST.get('comment_dept')
        comment = request.POST.get('comment')
        
        entry_by = Employee.objects.get(empcode = request.session.get('userid')).empcode
        entry_on = datetime.now()
        
        with connection.cursor() as cursor:
            
            insert_sql = " insert into Fabric_Plan_Comment(App_Buyer_Code,Style_No,Order_No,Process_Type,Comment_Person,Entry_By,Comment,Entry_On) Values(%s,%s,%s,%s,%s,%s,%s,%s) "
            cursor.execute(insert_sql,[buyer,style,order,process_type,comment_dept,entry_by,comment,entry_on])
        
        # return redirect('FabricPlanVsActualPage')
        return redirect(request.get_full_path()) 

# ------------------------------------- [ 01-10-25 last ] --------------------------------------

# from django.shortcuts import render,redirect
# from django.views import View
# from django.db import connection, connections
# from django.http import JsonResponse
# from Database.models import *
# from django.db.models import F
# from datetime import datetime, timedelta

# class FabricPlanVsActualView(View):
#     def get(self,request):
        
#         today = datetime.today()
        
#         if today.month < 4:
#             start_year = today.year - 1
#         else:
#             start_year = today.year

#         from_date = request.GET.get('from_date') or datetime(start_year, 4, 1).date()
#         to_date = request.GET.get('to_date') or datetime.now().date()
        
#         # to_date = datetime.now().date()
        
#         # from_date = request.GET.get('from_date') or datetime.now().date() - timedelta(30)
#         # to_date = request.GET.get('to_date') or datetime.now().date()
        
        
#         dropdown_buyers = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values(app_buyer_code = F("buyer_code__app_buyer_code"),buyer_name =F("buyer_code__buyer_name")).order_by('buyer_name')
        
#         comment = GlobalPermissions.objects.filter(deleted = False,menu_code = 'MU0078').values('perm_code__perm_name')
        
#         rights = [row['perm_code__perm_name'] for row in comment]
        
#         buyer_code = request.GET.get('buyer')
      
#         with connection.cursor() as cursor:
            
#             if call:= request.GET.get('call'):
#                 if call == 'get_comments':
#                     SelectedBuyer = request.GET.get('buyer_code') 
#                     SelectedStyle = request.GET.get('style') 
#                     SelectedOrder = request.GET.get('order')
#                     SelectedProcess = '' if request.GET.get('process_type') == 'None' else request.GET.get('process_type')
                    
#                     print('SelectedBuyer', SelectedBuyer)
#                     print('SelectedStyle', SelectedStyle)
#                     print('SelectedOrder', SelectedOrder)
#                     print('SelectedProcess', SelectedProcess)
#                     print('SelectedProcess', type(SelectedProcess))
                    
#                     if SelectedBuyer and SelectedStyle and SelectedOrder:
#                         sql_comments = """ select f.App_Buyer_Code, b.Buyer_Name, f.Process_Type, f.Style_No, f.Order_No, CAST(f.Entry_On AS DATE) AS Entry_Date, f.Entry_By, e.EmpName ,f.Comment 
#                                                 from Fabric_Plan_Comment f 
#                                                 join Buyer_Mt b on f.App_Buyer_Code = b.App_Buyer_Code
#                                                 join EmployeeDetails e on f.Entry_By = e.EmpCode
#                                                 where f.Process_Type = %s AND f.App_Buyer_Code = %s AND f.Style_No = %s  AND f.Order_No = %s """
                                                
#                         cursor.execute(sql_comments,[SelectedProcess,SelectedBuyer,SelectedStyle,SelectedOrder])
#                         comments = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                        
#                         print('comments ', comments)
                        
#                         return JsonResponse(comments,safe=False)
                    
#             sql = f""" 	select distinct
#                             mt.Is_Process
#                             ,s.BUYER_CODE
#                             ,mt.Tna_Id
#                             ,f.Comment
#                             ------merchant_name
#                             ,b.Buyer_Name
#                             ,s.Style_No,
#                             s.Order_No
#                             ---,p.Fab_Qlty
#                             ,S.Order_Date as Order_Rcv_Date,
#                             S.DELIVERY_DATE
#                             , MIN(p.Plan_Delivery_Date) as Plan_Delivery_Date
#                             ,MIN(dt.Plan_Date) as Plan_Start_Date
#                             ,MAX(dt.Plan_Date) as Plan_End_Date
#                             ---,(select Sum(r.REQ_QUANTITY) from appsdata.dbo.Order_REQ r where S.Order_No = r.ORDER_NO and S.Style_No = r.STYLE_NO AND R .ITEM_CODE ) as Required_Qty
#                             ---,(select Sum(dt.Plan_Qty) from Fabric_TNA_Mt mt2 join Fabric_TNA_Dt dt on mt2.Tna_Id = dt.Tna_Id where mt2.Is_Process = mt.Is_Process) as Plan_Qty
#                             ,(select Sum(dt.Plan_Qty) 
#                                 from Fabric_TNA_Mt mt2 
#                                 join Fabric_TNA_Dt dt on mt2.Tna_Id = dt.Tna_Id 
#                                 where mt2.Is_Process = mt.Is_Process 
#                                 and mt2.Tna_Id = mt.Tna_Id) as Plan_Qty
#                             ---,(select top 1 u.Unit_Name from PPC_ALLOCATE p join Fabric_TNA_Mt mt on p.Order_No = mt.Order_No and p.Style_No = mt.Style_No join Unit u on p.Planning_Unit = u.Unit_Code) as Allocate_Unit
#                             ,(select top 1 u.Unit_Name from PPC_ALLOCATE p join Unit u on p.Planning_Unit = u.Unit_Code WHERE s.Order_No = p.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS and s.Style_No = p.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS) as Allocate_Unit
#                             ,(select top 1 p.File_Handover_Date from PPC_ALLOCATE p join Fabric_TNA_Mt mt on p.Order_No = mt.Order_No and p.Style_No = mt.Style_No) as Handover_Date
#                             ,(SELECT isnull(SUM(o.ADJ_QUANTITY),0) FROM appsdata.dbo.ORDER_DT o WHERE  S.Order_no = o.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS
#                                 AND S.Style_No = o.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS) as Order_Qty
                                
#                             ,CASE WHEN mt.Is_Process IS NULL THEN 1 ELSE 0 END AS Is_Process_Sort

#                             from appsdata.dbo.order_st_mt s
#                                 left join  Fabric_TNA_Mt mt on mt.style_no = s.style_no COLLATE SQL_Latin1_General_CP1_CI_AS
#                                 and mt.order_no = s.order_no COLLATE SQL_Latin1_General_CP1_CI_AS
                                
#                                 left join Fabric_TNA_Dt dt on mt.Tna_Id = dt.Tna_Id 
#                                 left join Buyer_Mt b on S.Buyer_Code = b.App_Buyer_Code  COLLATE SQL_Latin1_General_CP1_CI_AS                         
#                                 left join PPC_ALLOCATE p on s.Order_No = p.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS and s.order_no=p.order_no COLLATE SQL_Latin1_General_CP1_CI_AS                   
#                                 ---left join appsdata.dbo.order_DT o on mt.Order_No = o.ORDER_NO
#                                 OUTER APPLY (
# 									SELECT TOP 1 Comment
# 									FROM Fabric_Plan_Comment fpc
# 									WHERE fpc.Order_No = s.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS
# 									  AND fpc.Style_No = s.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS AND fpc.Process_Type =Isnull(mt.Is_Process, '')
# 									ORDER BY fpc.Id DESC -- adjust based on your actual date column
# 								) f
                                        
#                             where 
#                                 S.Buyer_Code = '{buyer_code}' and s.BUYER_CODE <> 'DUMMY' and s.SHIPPED_STATUS = 'I' 
#                                 AND S.ORDER_DATE >= CAST('{from_date}' AS DATE)
#                                 AND S.ORDER_DATE <= CAST('{to_date}' AS DATE)
#                                 AND mt.Is_Process IN ('G', 'P')
#                                     ---and s.ORDER_NO = 'ISH/F-38/21'
#                                 ---AND s.ORDER_NO IN('ISH/F-38/20','ISH/F-38/348','ISH/F-38/189','ISH/F-38/370')
#                             group by 
#                                 mt.Buyer_Code,
#                                 b.Buyer_Name,
#                                 s.BUYER_CODE,
#                                 s.Style_No,
#                                 s.Order_No,
#                                 mt.Is_Process,
#                                 ---p.Fab_Qlty
#                                 S.Order_Date,
#                                 mt.Tna_Id
#                                 ,S.DELIVERY_DATE,
#                                 f.Comment
#                             order by
#                                 Is_Process_Sort, s.Order_No, mt.Is_Process, mt.Tna_Id desc
#                             -- order by
# 								-- s.Order_No, mt.Is_Process, mt.Tna_Id desc """
            
#             cursor.execute(sql)
#             data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
#             for row in data:
                
#                 Order_No = row['Order_No']
#                 Style_No = row['Style_No']
#                 IS_Process = row['Is_Process']
                
#                 with connections['ORACLE'].cursor() as cursor:
                    
#                     if IS_Process == 'G':
            
#                         sql_rcv = f""" select SUM(RD.QTY) QTY from RECEIVE_MT R JOIN RCV_ORD_DT RD ON R.RCV_NO=RD.RCV_NO 
#                                             JOIN ORDER_REQ O ON RD.ORDER_No =  O.ORDER_NO AND ITEM_GROUP ='FABRIC' AND O.ITEM_CODE = RD.ITEM_CODE
#                                             AND  O.ITEM_CODE IN (SELECT ITEM_CODE FROM ITEM_MT I WHERE IS_RAW = 'G')
#                                             where RD.ORDER_NO ='{Order_No}' AND TO_CHAR(R.RCV_DATE,'YYYY-MM-DD') <='{to_date}' """
                                            
#                         sql_rtn = f""" select ( SUM(RD.OK_QTY) + SUM(RD.REJ_QTY) + SUM(RD.DISP_QTY) ) RETURN_QTY from RETURN_ORD_DT RD  JOIN RETURN_MT RM 
#                                         ON RD.RTN_NO = RM.RTN_NO JOIN ORDER_REQ O ON O.ORDER_NO = RD.ORDER_NO AND O.ITEM_CODE = RD.ITEM_CODE 
#                                         AND O.ITEM_GROUP ='FABRIC' JOIN ITEM_MT I ON I.ITEM_CODE = RD.ITEM_CODE where RD.STYLE_NO = '{Style_No}' 
#                                         AND RD.ORDER_NO ='{Order_No}'  AND TO_CHAR(RM.RTN_DATE,'YYYY-MM-DD') <= '{to_date}'and IS_RAW = 'G' """
                                        
#                         sql_required = f""" SELECT SUM(O.REQ_QUANTITY) as REQ_QUANTITY  FROM Order_REQ  O
# 	                                            JOIN ITEM_MT M ON O.ITEM_CODE = M.ITEM_CODE AND M.IS_RAW='G' WHERE
#                                                 O.ORDER_NO ='{Order_No}' AND O.ITEM_GROUP ='FABRIC' """
                                        
#                     elif IS_Process == 'P':
                        
#                         sql_rcv = f""" select SUM(RD.QTY) QTY from RECEIVE_MT R JOIN RCV_ORD_DT RD ON R.RCV_NO=RD.RCV_NO 
#                                             JOIN ORDER_REQ O ON RD.ORDER_No =  O.ORDER_NO AND ITEM_GROUP ='FABRIC' AND O.ITEM_CODE = RD.ITEM_CODE
#                                             AND  O.ITEM_CODE IN (SELECT ITEM_CODE FROM ITEM_MT I WHERE IS_RAW = 'P')
#                                             where RD.ORDER_NO ='{Order_No}' AND TO_CHAR(R.RCV_DATE,'YYYY-MM-DD') <='{to_date}' """
                        
#                         sql_rtn = f""" select ( SUM(RD.OK_QTY) + SUM(RD.REJ_QTY) + SUM(RD.DISP_QTY) ) RETURN_QTY from RETURN_ORD_DT RD  JOIN RETURN_MT RM 
#                                         ON RD.RTN_NO = RM.RTN_NO JOIN ORDER_REQ O ON O.ORDER_NO = RD.ORDER_NO AND O.ITEM_CODE = RD.ITEM_CODE 
#                                         AND O.ITEM_GROUP ='FABRIC' JOIN ITEM_MT I ON I.ITEM_CODE = RD.ITEM_CODE where RD.STYLE_NO = '{Style_No}' 
#                                         AND RD.ORDER_NO ='{Order_No}'  AND TO_CHAR(RM.RTN_DATE,'YYYY-MM-DD') <= '{to_date}'and IS_RAW = 'P' """
                                        
#                         sql_required = f""" SELECT SUM(O.REQ_QUANTITY) as REQ_QUANTITY  FROM Order_REQ  O
# 	                                            JOIN ITEM_MT M ON O.ITEM_CODE = M.ITEM_CODE AND M.IS_RAW='P' WHERE
#                                                 O.ORDER_NO ='{Order_No}' AND O.ITEM_GROUP ='FABRIC' """
                        
#                     else:
                        
#                         sql_rcv = f""" select SUM(RD.QTY) QTY from RECEIVE_MT R JOIN RCV_ORD_DT RD ON R.RCV_NO=RD.RCV_NO JOIN ORDER_REQ O ON RD.ORDER_No = 
#                                         O.ORDER_NO AND ITEM_GROUP ='FABRIC' AND O.ITEM_CODE = RD.ITEM_CODE
#                                         where RD.ORDER_NO ='{Order_No}' AND TO_CHAR(R.RCV_DATE,'YYYY-MM-DD') <='{to_date}' """
                        
#                         sql_rtn = f""" select ( SUM(RD.OK_QTY) + SUM(RD.REJ_QTY) + SUM(RD.DISP_QTY) ) RETURN_QTY from RETURN_ORD_DT RD  JOIN RETURN_MT RM 
#                                         ON RD.RTN_NO = RM.RTN_NO JOIN ORDER_REQ O ON O.ORDER_NO = RD.ORDER_NO AND O.ITEM_CODE = RD.ITEM_CODE 
#                                         AND O.ITEM_GROUP ='FABRIC' JOIN ITEM_MT I ON I.ITEM_CODE = RD.ITEM_CODE where RD.STYLE_NO = '{Style_No}' 
#                                         AND RD.ORDER_NO ='{Order_No}'  AND TO_CHAR(RM.RTN_DATE,'YYYY-MM-DD') <= '{to_date}' """
                                        
#                         sql_required = f""" SELECT SUM(O.REQ_QUANTITY) as REQ_QUANTITY  FROM Order_REQ  O
# 	                                            JOIN ITEM_MT M ON O.ITEM_CODE = M.ITEM_CODE WHERE
#                                                 O.ORDER_NO ='{Order_No}' AND O.ITEM_GROUP ='FABRIC' """
                                                
#                     sql_item = f""" select WM_CONCAT(DISTINCT item_subgroup) as Fab_Qlty from item_mt  where item_code in
#                                         (select item_code from MERCH_ORDER_COLOR_DT where style_no='{Style_No}' and order_no='{Order_No}') """
                    
                    
#                     item_sql = f"""
#                         SELECT DISTINCT A.ORDER_NO, 
#                                         A.order_color AS COLOR_COMBO
#                         FROM MERCH_ORDER_COLOR_SIZE_AVG_DT A
#                         JOIN ORDER_ST_MT S ON A.STYLE_NO = S.STYLE_NO AND A.ORDER_NO = S.ORDER_NO
#                         WHERE A.ORDER_NO = '{Order_No}'
#                     """
                                        
#                     cursor.execute(sql_rcv)
#                     QTY = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
#                     cursor.execute(sql_rtn)
#                     RETURN_QTY = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
#                     cursor.execute(sql_required)
#                     REQ_QUANTITY = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
#                     cursor.execute(sql_item)
#                     fab_qlty = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
#                     cursor.execute(item_sql)
#                     cols = [c[0] for c in cursor.description]
#                     ItemCode = [dict(zip(cols, db_row)) for db_row in cursor.fetchall()]

#                     # ---- flatten + quote ----
#                     colours = [
#                         c.strip()
#                         for item in ItemCode
#                         for c in item['COLOR_COMBO'].split(',')
#                         if c.strip()
#                     ]
#                     row['ColorName'] = ','.join(f"{c}" for c in colours)
#                     # fab_color = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]

                    
                    
                    
#                     cursor.close()
                    
#                     required_qty = [row['REQ_QUANTITY'] if row['REQ_QUANTITY'] is not None else 0 for row in REQ_QUANTITY][0] if REQ_QUANTITY else 0
#                     qty = [row['QTY'] if row['QTY'] is not None else 0 for row in QTY][0] if QTY else 0
#                     return_qty = [row['RETURN_QTY'] if row['RETURN_QTY'] is not None else 0 for row in RETURN_QTY][0] if RETURN_QTY else 0
#                     FabQlty = [row['FAB_QLTY'] if row['FAB_QLTY'] is not None else 0 for row in fab_qlty][0] if fab_qlty else 0
                    
#                     # ColorName = [row['COLOR_COMBO'] if row['COLOR_COMBO'] is not None else 0 for row in fab_color][0] if fab_color else 'N/A'
                    
#                     actual_qty = qty - return_qty
                    
#                     def calculate_variance(plan_qty, actual_qty):
#                         """
#                         Calculate variance and variance percentage.
#                         If Plan_Qty or Required_Qty is 0, handle gracefully.
#                         """
#                         if not plan_qty or not actual_qty:  # Handle None or 0 values
#                             return 0, 0

#                         variance = abs(float(actual_qty) - float(plan_qty))
#                         variance_percentage = round((variance / plan_qty) * 100, 2) if plan_qty != 0 else 0
#                         return variance, variance_percentage
                    
#                     # for row in data:
#                     # required_qty = row.get('Required_Qty',0) or 0
#                     # req_qty = row.get('required_qty',0) or 0
#                     plan_qty = row.get('Plan_Qty',0) or 0
#                     variance , variance_percentage = calculate_variance(plan_qty,actual_qty)

#                     row['Actual_Qty'] = actual_qty
#                     row["Variance"] = variance
#                     row["Variance_Percentage"] = variance_percentage
#                     row['Required_Qty'] = required_qty
#                     row['Fab_Qlty'] = FabQlty
#                     # row['ColorName'] = ColorName
                    
#         previous_order = None
#         for row in data:
#             row['outline'] = row['Order_No'] != previous_order
#             previous_order = row['Order_No']
                    
#         search_indices = list(range(29))
        
#         context = {
#             'data':data,
#             'rights': rights,
#             'search_indices': search_indices,
#             'dropdown_buyers':dropdown_buyers,
#             'main_buttons': True,
#             "base_rights" : request.base_rights,
#             'from_date': from_date,
#             'to_date': to_date,
#         }

#         return render(request,'fabric_plan_vs_actual.html',context)
    
#     def post(self, request):
        
#         buyer = request.POST.get('buyer_code')
#         style = request.POST.get('style')
#         order = request.POST.get('order')
#         # process_type = 'G' if request.POST.get('process_type') == 'Greige' else 'P'
#         print(request.POST.get('process_type'))
#         if request.POST.get('process_type') == 'Greige':
#             process_type = 'G'
#         elif request.POST.get('process_type') == 'Process':
#             process_type = 'P'
#         else:
#             process_type = ''
    
#         comment_dept = request.POST.get('comment_dept')
#         comment = request.POST.get('comment')
        
#         entry_by = Employee.objects.get(empcode = request.session.get('userid')).empcode
#         entry_on = datetime.now()
        
#         with connection.cursor() as cursor:
            
#             insert_sql = " insert into Fabric_Plan_Comment(App_Buyer_Code,Style_No,Order_No,Process_Type,Comment_Person,Entry_By,Comment,Entry_On) Values(%s,%s,%s,%s,%s,%s,%s,%s) "
#             cursor.execute(insert_sql,[buyer,style,order,process_type,comment_dept,entry_by,comment,entry_on])
        
#         # return redirect('FabricPlanVsActualPage')
#         return redirect(request.get_full_path())
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
#     # @csrf_exempt  # This exempts CSRF check for simplicity, but you should use proper CSRF handling
#     # def save_data(request):
#     #     if request.method == 'POST':
#     #         try:
#     #             data = json.loads(request.body)

#     #             buyer = data.get('buyer_code')
#     #             style = data.get('style')
#     #             order = data.get('order')
#     #             process_type = 'G' if data.get('process_type') == 'Greige' else 'P'
#     #             comment_dept = data.get('comment_dept')
#     #             comment = data.get('comment')
#     #             entry_by = Employee.objects.get(empcode=request.session.get('userid')).empcode
#     #             entry_on = datetime.now()  # Current timezone-aware datetime

#     #             # Insert the data into the database
#     #             with connection.cursor() as cursor:
#     #                 insert_sql = """
#     #                     INSERT INTO Fabric_Plan_Comment
#     #                     (App_Buyer_Code, Style_No, Order_No, Process_Type, Comment_Person, Entry_By, Comment, Entry_On)
#     #                     VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
#     #                 """
#     #                 cursor.execute(insert_sql, [buyer, style, order, process_type, comment_dept, entry_by, comment, entry_on])

#     #             return JsonResponse({'success': True})

#     #         except Exception as e:
#     #             return JsonResponse({'success': False, 'error': str(e)})

#     #     return JsonResponse({'success': False, 'error': 'Invalid request method'})