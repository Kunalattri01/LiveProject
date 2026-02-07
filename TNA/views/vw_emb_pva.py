from django.shortcuts import render,redirect
from django.views import View
from django.db import connection, connections
from django.http import JsonResponse
from Database.models import *
import pandas as pd
from django.db.models import F
from datetime import datetime, timedelta

class EmbPVAView(View):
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
                                user_id = request.session.get('userid') ).values(apps_buyer_code = F("buyer_code__app_buyer_code"),
                                    buyer_name =F("buyer_code__buyer_name")).order_by('buyer_name')
                               
                                
        # ----------------- [ for comment filling rights ] -----------------------
        comment_rights = GlobalPermissions.objects.filter(deleted = False,menu_code = 'MU0078',user_id = request.session.get('userid')).values('perm_code')
        has_right = [row['perm_code'] for row in comment_rights]
        
        
        with connection.cursor() as cursor:

            if call:= request.GET.get('call'):
                
                # ------------------------ [ Get Saved Comments ] -------------------
                if call == 'get_comments':
            
                    SelectedBuyer = request.GET.get('buyer_code') 
                    SelectedStyle = request.GET.get('style') 
                    SelectedOrder = request.GET.get('order')
                    SelectedProcess = request.GET.get('process_type')
                    
                    if SelectedBuyer and SelectedStyle and SelectedOrder:
                        
                        sql_comments = """ select f.App_Buyer_Code, b.Buyer_Name, f.Process_Type, f.Style_No, f.Order_No, 
                                                FORMAT(f.Entry_On, 'dd-MMM-yy') AS Entry_Date, f.Entry_By, e.EmpName ,f.Comment 
                                                from Fabric_Plan_Comment f 
                                                join Buyer_Mt b on f.App_Buyer_Code = b.App_Buyer_Code
                                                join EmployeeDetails e on f.Entry_By = e.EmpCode
                                                where f.Process_Type = %s AND f.App_Buyer_Code = %s AND f.Style_No = %s  AND f.Order_No = %s """
                                                
                        cursor.execute(sql_comments,[SelectedProcess,SelectedBuyer,SelectedStyle,SelectedOrder])
                        comments = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(comments, safe=False)
            
            # ------------------------ [ Get Report Data ] -------------------
            sql_report = f""" Select distinct mt.Is_Process, s.BUYER_CODE, mt.Tna_Id, f.Comment, b.Buyer_Name, s.STYLE_NO, s.ORDER_NO ,S.Order_Date as Order_Rcv_Date, S.DELIVERY_DATE
                                ,MIN(p.Plan_Delivery_Date) as Plan_Delivery_Date ,MIN(dt.Plan_Date) as Plan_Start_Date ,MAX(dt.Plan_Date) as Plan_End_Date
                                 ------merchant_name
                                ,(select Sum(dt.Plan_Qty) from Fabric_TNA_Mt mt2 join Fabric_TNA_Dt dt on mt2.Tna_Id = dt.Tna_Id where mt2.Is_Process = mt.Is_Process and mt2.Tna_Id = mt.Tna_Id) as Plan_Qty
                                ,(select top 1 u.Unit_Name from PPC_ALLOCATE p join Unit u on p.Planning_Unit = u.Unit_Code WHERE s.Order_No = p.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS and s.Style_No = p.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS) as Allocate_Unit
                                ,(select top 1 p.File_Handover_Date from PPC_ALLOCATE p join Fabric_TNA_Mt mt on p.Order_No = mt.Order_No and p.Style_No = mt.Style_No) as Handover_Date
                                ,(SELECT isnull(SUM(o.ADJ_QUANTITY),0) FROM appsdata.dbo.ORDER_DT o WHERE  S.Order_no = o.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS AND S.Style_No = o.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS) as Order_Qty
                                    
                                ,CASE 
                                    WHEN 
                                        mt.Is_Process IS NULL THEN 1 
                                    ELSE 0 
                                    END AS Is_Process_Sort

                                from appsdata.dbo.order_st_mt s

                                left join  Fabric_TNA_Mt mt on mt.style_no COLLATE SQL_Latin1_General_CP1_CI_AS = s.style_no and mt.order_no COLLATE SQL_Latin1_General_CP1_CI_AS = s.order_no and mt.Is_Process = 'E'
                                left join Fabric_TNA_Dt dt on mt.Tna_Id = dt.Tna_Id 
                                left join Buyer_Mt b on S.Buyer_Code = b.App_Buyer_Code  COLLATE SQL_Latin1_General_CP1_CI_AS                         
                                left join PPC_ALLOCATE p on s.Order_No = p.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS and s.order_no=p.order_no COLLATE SQL_Latin1_General_CP1_CI_AS                   
                                Join appsdata.dbo.MERCH_ORDER_COLOR_DT M ON S.ORDER_NO = M.ORDER_NO 
                                    and (m.ITEM_CODE LIKE'%SCHI%' OR m.ITEM_CODE LIKE'%EMB%'  OR m.ITEM_CODE LIKE'%Shiff%' or m.item_code like'%Emb.%')
                                OUTER APPLY (
                                    SELECT TOP 1 Comment
                                    FROM Fabric_Plan_Comment fpc
                                    WHERE fpc.Order_No = s.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS
                                        AND fpc.Style_No = s.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS AND fpc.Process_Type =Isnull(mt.Is_Process, '')
                                    ORDER BY fpc.Id DESC
                                ) f
                                            
                                where 
                                    S.Buyer_Code = '{buyer_code}' and s.BUYER_CODE <> 'DUMMY' and s.SHIPPED_STATUS = 'I' 
                                    AND S.ORDER_DATE >= CAST('{from_date}' AS DATE)
                                    AND S.ORDER_DATE <= CAST('{to_date}' AS DATE)
                                group by 
                                    mt.Buyer_Code, b.Buyer_Name, s.BUYER_CODE, s.Style_No, s.Order_No, mt.Is_Process, S.Order_Date, mt.Tna_Id, S.DELIVERY_DATE, f.Comment
                                    ---p.Fab_Qlty 
                                order by
                                    Is_Process_Sort, s.Order_No, mt.Is_Process, mt.Tna_Id desc """
                                    
            cursor.execute(sql_report)
            report_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
            
        order_no_list = list({row['ORDER_NO'] for row in report_data})  # Using a set comprehension for uniqueness
        order_no_str = ", ".join(f"'{o}'" for o in order_no_list)  
        
        
        with connections['ORACLE'].cursor() as cursor:
            
            if report_data:
                
                # ------------------------------------- [ Receive Qty ] ------------------------
                sql_rcv = f""" Select SUM(RD.QTY) QTY, RD.ORDER_NO
                                    from RECEIVE_MT R 
                                    JOIN RCV_ORD_DT RD ON R.RCV_NO = RD.RCV_NO 
                                    JOIN ORDER_REQ O ON RD.ORDER_NO = O.ORDER_NO AND ITEM_GROUP = 'FABRIC' AND O.ITEM_CODE = RD.ITEM_CODE AND O.PROCESS_NAME IN('EMBROIDERY','COMP EMB')
                                    join po_dt pd on rd.po_no=pd.po_no and rd.ORDER_NO=pd.ORDER_NO and pd.item_code=rd.item_code
                                    join po_mt pm on pd.po_no=pm.po_no and pm.process in('EMBROIDERY','COMP EMB')
                                    where 
                                        RD.ORDER_NO IN ({order_no_str}) AND TO_CHAR(R.RCV_DATE,'YYYY-MM-DD') <='{to_date}'
                                    GROUP BY 
                                        RD.ORDER_NO """
                                    
                cursor.execute(sql_rcv)                
                Rcv_Qty = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                    
                # ------------------------------------- [ Return Qty ] ------------------------
                sql_rtn = f""" Select ( SUM(RD.OK_QTY) + SUM(RD.REJ_QTY) + SUM(RD.DISP_QTY) ) RETURN_QTY, RD.ORDER_NO
                                    from RETURN_ORD_DT RD
                                    JOIN RETURN_MT RM ON RD.RTN_NO = RM.RTN_NO 
                                    JOIN ORDER_REQ O ON O.ORDER_NO = RD.ORDER_NO AND O.ITEM_CODE = RD.ITEM_CODE AND O.ITEM_GROUP ='FABRIC'  AND O.PROCESS_NAME IN('EMBROIDERY','COMP EMB')
                                    join po_dt pd on rd.po_no=pd.po_no and rd.order_no=pd.order_no and pd.item_code=rd.item_code
                                    join po_mt pm on pd.po_no=pm.po_no and pm.process in('EMBROIDERY','COMP EMB')
                                    JOIN ITEM_MT I ON I.ITEM_CODE = RD.ITEM_CODE 
                                    where 
                                        RD.ORDER_NO IN ({order_no_str}) AND TO_CHAR(RM.RTN_DATE,'YYYY-MM-DD') <= '{to_date}' 
                                    GROUP BY 
                                        RD.ORDER_NO """
                
                cursor.execute(sql_rtn)                
                Rtn_Qty = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]                       
                        
                        
                # ------------------------------------- [ Return Qty ] ------------------------
                sql_required = f""" SELECT SUM(O.REQ_QUANTITY) as REQ_QUANTITY, O.ORDER_NO
                                        FROM Order_REQ  O
                                        JOIN ITEM_MT M ON O.ITEM_CODE = M.ITEM_CODE AND O.PROCESS_NAME IN('EMBROIDERY','COMP EMB') 
                                        WHERE 
                                            O.ORDER_NO IN ({order_no_str}) AND O.ITEM_GROUP = 'FABRIC'
                                        GROUP BY 
                                            O.ORDER_NO """
                                        
                cursor.execute(sql_required)                
                Req_Qty = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
                # ------------------------ [ Get Fab_Qlty ] -------------------    
                sql_item = f""" select WM_CONCAT(DISTINCT item_subgroup) as Fab_Qlty, ORDER_NO 
                                        from ORDER_REQ 
                                        where 
                                            ITEM_GROUP='FABRIC' AND order_no IN({order_no_str}) and PROCESS_NAME IN('EMBROIDERY','COMP EMB') 
                                        GROUP BY 
                                            ORDER_NO"""
                cursor.execute(sql_item)
                fab_qlty = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
        # --------------------- [ Formatting ] -----------------------------------
        if report_data:
            
            df_report = pd.DataFrame(report_data)
            
            if Rcv_Qty:
                df_rcv = pd.DataFrame(Rcv_Qty)
                df_report = df_report.merge(df_rcv, on=['ORDER_NO'], how="left")
                df_report = df_report.fillna(0)
                
                df_report['Actual_Qty'] = df_report['QTY']
                                
            if Rtn_Qty:
                df_rtn = pd.DataFrame(Rtn_Qty)
                df_report = df_report.merge(df_rtn, on=['ORDER_NO'], how="left")
                df_report = df_report.fillna(0)
                
                df_report['Actual_Qty'] = df_report['QTY'] - df_report['RETURN_QTY']
                
            if Req_Qty:
                df_req = pd.DataFrame(Req_Qty)
                df_report = df_report.merge(df_req, on=['ORDER_NO'], how="left")
                df_report = df_report.fillna(0)
                
            if fab_qlty:
                df_fab = pd.DataFrame(fab_qlty)
                df_report = df_report.merge(df_fab, on=['ORDER_NO'], how="left")
                df_report = df_report.fillna('')
                
            report_data = df_report.to_dict(orient='records')
            
        search_indices = list(range(19))
        
        context = {
            'base_rights' : request.base_rights,
            'main_buttons': True,
            'from_date': from_date,
            'to_date': to_date,
            'dropdown_buyers': dropdown_buyers,
            'rights': has_right,
            'search_indices': search_indices,
            'report_data': report_data,
        }
        
        return render(request,'emb_pva.html',context)
    
    def post(self, request):
        
        entry_on = datetime.now()
        entry_by = request.session.get('userid')
        
        buyer = request.POST.get('buyer_code')
        style = request.POST.get('style')
        order = request.POST.get('order')
        comment_dept = request.POST.get('comment_dept')
        comment = request.POST.get('comment')
        process_type = request.POST.get('process_type')
        
        with connection.cursor() as cursor:
            
            insert_sql = """ insert into Fabric_Plan_Comment(App_Buyer_Code, Style_No, Order_No, Process_Type, Comment_Person, Entry_By, Comment, Entry_On) Values(%s, %s, %s, %s, %s, %s, %s, %s) """
            cursor.execute(insert_sql, [buyer, style, order, process_type, comment_dept, entry_by, comment, entry_on])
        
        return redirect(request.get_full_path())