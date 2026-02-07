from django.shortcuts import render, redirect
from django.views import View
from Database.models import *
from django.db import connections, connection
from django.http import JsonResponse, HttpResponse
from UserInterface.utils import Export_Excel
from datetime import date, datetime
from itertools import zip_longest
import datetime
from django.db.models import F

class ProductionPvaView(View):
    def get(self, request):
        
        login_person = request.session.get('userid')
        entry_on = datetime.datetime.now()
        
        dropdown_unit = GlobalPermissions.objects.filter(deleted = False, perm_type = "Unit", 
                user_id = request.session.get('userid')).values("unit_code",
                unit_name=F('unit_code__unit_name')).order_by('unit_code__unit_name')
        
        
        buyer = request.GET.get('buyer') or ''
        unit = request.GET.get('unit') or ''
        comment = request.GET.get('comment-input') or ''
        shipped_status = request.GET.get('shipped_status')
        
        
        if unit:
            unit_filter = f"AND A.Planning_Unit = '{unit}'"
            
        else:
            unit_code_list = [row['unit_code'] for row in dropdown_unit]
            unit_code_str = ','.join([f"'{code}'" for code in unit_code_list])
            unit_filter = f"AND A.Planning_Unit IN ({unit_code_str})"
        
        
        with connection.cursor() as cursor:
            
            sql_buyers = f""" SELECT DISTINCT P.BUYER_NAME AS BUYER_CODE, b.BUYER_NAME FROM PPC_ALLOCATE P
                                JOIN BUYER_MT B ON P.BUYER_NAME = B.APP_BUYER_CODE
								Join GlobalPermissions G on B.Buyer_Code = G.Buyer_Code and G.Deleted = 0 and G.User_Id = '{login_person}'
                                ORDER BY BUYER_NAME """
            
            cursor.execute(sql_buyers)
            dropdown_buyers = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            sql_unit = f""" SELECT DISTINCT P.PLANNING_UNIT, U.UNIT_NAME FROM PPC_ALLOCATE P
                                join Unit U on P.PLANNING_UNIT = U.UNIT_CODE
                                join GlobalPermissions G on P.PLANNING_UNIT = G.Unit_Code and G.User_Id = '{login_person}' and G.Deleted = 0
                                ORDER BY U.UNIT_NAME """
            cursor.execute(sql_unit)
            unitName = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            sql_processName = f""" select Seq_No, Process_Type_Name from ProcessType 
                                        WHERE Process_Type = 'PRODUCTION' AND Seq_No IS NOT NULL 
                                        ORDER BY Seq_No """
            cursor.execute(sql_processName)
            processName = [
                            {cursor.description[i][0]: (value.lower().strip() if cursor.description[i][0] == "Process_Type_Name" else value)
                            for i, value in enumerate(row)}
                            for row in cursor.fetchall()
            ]

           # ================================= [ MAIN Report Query ] ==================================
            sql_tableData = f""" SELECT A.Buyer_Name, C.Comment, A.Style_No, A.Order_No, A.Order_Date,
                                        --- A.Color_Combo,
                                        A.Ex_Factory,
                                        A.Planning_Unit,
                                        A.File_Handover_Date,
                                        A.Plan_Delivery_Date,
                                        A.Actual_Delv_Date,
                                        DATEDIFF(DAY, A.Min_Plan_Delivery_Date, GETDATE()) AS Delay_Days,
                                        P.Seq_No,
                                        P.Process_Type_Name as Process_Name,
                                        U.Unit_Name as Unit,
                                        B.Buyer_Name AS Real_Name,
                                        Dt.Process_Plan,
                                        m.Tna_Id,
                                        m.Is_Approved,
                                        m.Is_Reviewed,
                                        m.Order_Qty,
                                        M.EX_PER,
                                        M.EX_Qty,
                                        m.Max_Plan_Qty as Plan_Qty  
                                    FROM ProcessType P

                                    LEFT JOIN (
                                        SELECT 
                                            Buyer_Name,
                                            Style_No,
                                            Order_No,
                                            Order_Date,
                                            --- Color_Combo,
                                            MIN(Ex_Factory) AS Ex_Factory,
                                            Planning_Unit,
                                            MIN(File_Handover_Date) AS File_Handover_Date,
                                            MIN(Plan_Delivery_Date) AS Min_Plan_Delivery_Date,
                                            MAX(Plan_Delivery_Date) AS Plan_Delivery_Date,
                                            MAX(Actual_Delv_Date) AS Actual_Delv_Date
                                        FROM 
                                            PPC_ALLOCATE
                                        WHERE 
                                            Buyer_Name = '{buyer}' 
                                            
                                            --- AND Planning_Unit = '{unit}'
                                        GROUP BY 
                                            Buyer_Name, Style_No, Order_No, Order_Date, Planning_Unit
                                    ) A ON 1 = 1

                                    JOIN Unit U ON U.Unit_Code = A.Planning_Unit
                                    JOIN Buyer_Mt B ON A.Buyer_Name = B.App_Buyer_Code
                                    LEFT JOIN Production_TNA_Mt M ON A.Style_No = M.Style_No AND A.Order_No = M.Order_No AND A.Planning_Unit = M.Unit_Name
                                    OUTER APPLY ( SELECT TOP 1 Comment FROM Production_Plan_Comment c WHERE c.Buyer_Code = A.Buyer_Name AND c.Style_No = A.Style_No AND c.Order_No = A.Order_No ORDER BY c.Id DESC ) C
                                    LEFT JOIN (
                                        SELECT 
                                            Tna_Id,
                                            Process_Name,
                                            SUM(Plan_Qty) AS Process_Plan
                                        FROM Production_TNA_Dt
                                        GROUP BY Tna_Id, Process_Name
                                    ) Dt ON M.Tna_Id = Dt.Tna_Id AND P.Process_Type_Name = Dt.Process_Name
                                    JOIN appsdata.DBO.order_st_mt O ON A.Order_No COLLATE Latin1_General_CI_AS = o.ORDER_NO COLLATE Latin1_General_CI_AS AND O.SHIPPED_STATUS = '{shipped_status}'
                                    WHERE 
                                        P.Process_Type = 'PRODUCTION' 
                                        AND P.Seq_No IS NOT NULL 
                                        AND P.Active = 1
                                        AND A.Buyer_Name = '{buyer}' 
                                        --- AND A.Planning_Unit = '{unit}'
                                        {unit_filter}

                                    ORDER BY 
                                        A.Order_No, P.Seq_No; """
            
                                              
            cursor.execute(sql_tableData)
            tableData = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
   
            fetch_style_no = [row['Style_No'] for row in tableData]
            fetch_order_no = [row['Order_No'] for row in tableData]
            
            style_str = ",".join(f"'{s}'" for s in fetch_style_no)
            order_str = ",".join(f"'{o}'" for o in fetch_order_no)
        
            cursor.close()
            
        with connections['ORACLE'].cursor() as cursor:
            
            for row in tableData:
                # ======================== [ Order Qty From Oracle ] ==================================
                sql_orderQty = f""" select sum(o.Quantity) as ORDER_QUANTITY
                                    from order_st_mt s
                                    join order_dt o on s.style_no=o.style_no and s.order_no=o.order_no
                                    JOIN BUYER_MT B ON S.BUYER_CODE=B.BUYER_CODE
                                    where s.order_no='{row['Order_No']}' AND s.style_no = '{row['Style_No']}' AND s.buyer_code = '{row['Buyer_Name']}'
                                    group by 
                                    B.BUYER_NAME,s.Buyer_code,s.style_no,s.order_no,s.Order_date,
                                    o.Excess_Per,o.delivery_date """
                
                cursor.execute(sql_orderQty)
                query_result = cursor.fetchone()
                
                row['Order_Qty'] = query_result[0] if query_result else 0
            
            # =============================== [ To fetch the Actual Qty of Respective Process( Cutting, fabrication, etc) ] =====================
            if tableData:
                oracle = f""" SELECT * FROM (
                                SELECT C.ACTCUT_NO CHALLAN_NO,TRUNC(C.ACTCUT_DATE) CHALLAN_DATE,C.STYLE_NO,C.ORDER_NO,SUM(QTY) TOTAL_QTY,'CUTTING' AS PROCESS
                                ,U_ID ,'1' AS SNO FROM ACTCUT_MT  C
                                JOIN ACTCUT_DT D ON C.ACTCUT_NO=D.ACTCUT_NO
                                WHERE ---(C.STYLE_NO,C.ORDER_NO) IN(SELECT STYLE_NO,ORDER_NO FROM ORDER_ST_MT WHERE BUYER_CODE='MNG' AND SHIPPED_STATUS='I')--='800788KP HUG' 
                                ---C.STYLE_NO='800788KP HUG' AND C.ORDER_NO='ISH/F-38/6'
                                C.STYLE_NO IN ({style_str}) AND C.ORDER_NO IN ({order_str})
                                --- AND U_ID='A-113'
                                GROUP BY C.ACTCUT_NO,C.ACTCUT_DATE ,C.STYLE_NO,C.ORDER_NO,U_ID
                            union
                                SELECT RECPT_NO CHALLAN_NO,TRUNC(RCV_DATE) CHALLAN_DATE,STYLE_NO,ORDER_NO,TOTAL_QTY, process 
                                ,u_id,'3' AS SNO FROM PRODUCTION_RECEIPT_MT WHERE  RCV_TYPE='F' AND PROCESS IN('FABRICATION','STITCHING') 
                                --- AND  STYLE_NO='800788KP HUG' 
                                AND STYLE_NO IN ({style_str})
                                --- AND U_ID='A-113'
                            union
                                SELECT RECPT_NO CHALLAN_NO,TRUNC(RCV_DATE) CHALLAN_DATE,STYLE_NO,ORDER_NO,TOTAL_QTY, process 
                                ,u_id,'3' AS SNO FROM PRODUCTION_RECEIPT_MT WHERE  RCV_TYPE='F' AND PROCESS IN('ADDA WORK') 
                                --- AND  STYLE_NO='800788KP HUG' 
                                AND STYLE_NO IN ({style_str})
                                --- AND U_ID='A-113'
                            union
                                SELECT RECPT_NO CHALLAN_NO,TRUNC(RCV_DATE) CHALLAN_DATE,STYLE_NO,ORDER_NO,TOTAL_QTY, process 
                                ,u_id,'3' AS SNO FROM PRODUCTION_RECEIPT_MT WHERE  RCV_TYPE='F' AND PROCESS IN('COMP EMB') 
                                --- AND  STYLE_NO='800788KP HUG' 
                                AND STYLE_NO IN ({style_str})
                                --- AND U_ID='A-113'
                            union
                                SELECT RECPT_NO CHALLAN_NO,TRUNC(RCV_DATE) CHALLAN_DATE,STYLE_NO,ORDER_NO,TOTAL_QTY, process
                                ,u_id,'3' AS SNO FROM PRODUCTION_RECEIPT_MT WHERE  RCV_TYPE='F' AND PROCESS IN('PACKING') 
                                --- AND STYLE_NO='800788KP HUG' 
                                AND STYLE_NO IN ({style_str})
                                --- AND U_ID='A-113'
                            union
                                SELECT RECPT_NO CHALLAN_NO,TRUNC(RCV_DATE) CHALLAN_DATE,STYLE_NO,ORDER_NO,TOTAL_QTY,'FINISHING' as process
                                ,u_id,'5' AS SNO FROM FINISHING_RECEIPT_MT WHERE 
                                --- STYLE_NO='800788KP HUG' 
                                STYLE_NO IN ({style_str}) --- AND U_ID='A-113'
                                ) AAA 
                                ORDER BY  CHALLAN_DATE,SNO,STYLE_NO,ORDER_NO """
                                
                cursor.execute(oracle)
                oracle_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                
                if call:= request.GET.get('call'):
                    
                    if call == 'get_issue':
                        order_no = request.GET.get('order_no')
                        
                        if order_no:
                            sql_1 = """   SELECT TO_CHAR(FM.ISSUE_DATE, 'DD-Mon-YY') AS ISSUE_DATE, FM.FAB_ISSUE_NO, 
                                            FM.VENDOR_CODE, V.VENDOR_NAME, NVL(SUM(FD.QTY),0) as ISSUE_QTY, ITEM_CODE
                                            FROM FAB_CUT_ISSUE_DT FD 
                                            JOIN FAB_CUT_ISSUE_MT FM ON FD.FAB_ISSUE_NO=FM.FAB_ISSUE_NO 
                                            JOIN APVENDOR_MT V ON FM.VENDOR_CODE=V.VENDOR_CODE
                                                WHERE ORDER_NO = %s
                                            GROUP BY 
                                                FM.ISSUE_DATE,FM.FAB_ISSUE_NO,FM.VENDOR_CODE,V.VENDOR_NAME, ITEM_CODE """
                                                
                            cursor.execute(sql_1, (order_no,))
                            issue_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                            
                            return JsonResponse(issue_data, safe=False)
                
            cursor.close()
        
        # ================================== [ Ajax to fetch the comments ] ====================================
        with connection.cursor() as cursor:
            
            if call:= request.GET.get('call'):
                if call == 'fetch_comments':
                    buyer_code = request.GET.get('buyer1')
                    style_no = request.GET.get('style1')
                    order_no = request.GET.get('order1')
                    
                    if buyer_code and style_no and order_no:
                        
                        getComment = f""" select P.*, E.EmpName as Username from Production_Plan_Comment P 
                                            Join EmployeeDetails E on P.Comment_by = E.EmpCode
                                            where P.Buyer_Code='{buyer_code}' and P.Style_No='{style_no}' 
                                            and P.Order_No='{order_no}' """
                        cursor.execute(getComment)
                        get_comment = [
                            {cursor.description[i][0]: (value.date().strftime('%d-%m-%Y') if isinstance(value, datetime.datetime) else value) for i, value in enumerate(row)}
                            for row in cursor.fetchall()
                        ]
                        return JsonResponse(get_comment, safe=False)
                    else:
                        return JsonResponse ([], safe=False)
                # elif call == 'dtl_report':
                    
                #     return JsonResponse(oracle_data, safe=False)
                
                elif call == 'review_tna':
                    Tna_Id = request.GET.get('Tna_Id')
                    Type = request.GET.get('Type')

                    if Tna_Id and Type == 'Review':
                        
                        try:
                            sql = """ update Production_TNA_Mt set Is_Reviewed = 1, Reviwed_By = %s, Reviwed_On = %s where Tna_Id = %s """
                            cursor.execute(sql,(login_person, entry_on, Tna_Id))
                            
                            context = { 'status': 1, 'msg': 'The Tna Has Reviewed Successfully', 'type': 'Review' }
                            
                        except:
                            context = { 'status': 0, 'msg': 'Unable to Update the Review Status', 'type': 'Review' }
                            
                        return JsonResponse(context,safe=False)
                    
                    elif Tna_Id and Type == 'Approve':
                        try:
                            sql = """ update Production_TNA_Mt set Is_Approved = 1, Approved_By = %s, Approved_On = %s where Tna_Id = %s """
                            cursor.execute(sql,(login_person, entry_on, Tna_Id))
                            
                            context = { 'status': 1, 'msg': 'The Tna Has Approved Successfully', 'type': 'Approve' }
                            
                        except:
                            context = { 'status': 0, 'msg': 'Unable to Update the Approval Status', 'type': 'Approve' }
                        
                        return JsonResponse(context,safe=False)                      
                
                elif call == 'actual_dpr':  # dpr : Daily Production Report
                    Process = request.GET.get('Process')
                    Style_No = request.GET.get('Style_No')
                    Order_No = request.GET.get('Order_No')
                    
                    dpr_actual = []
                    
                    if Process:
                        total_actual = 0
                        for row in oracle_data:
                            if row['PROCESS'] == Process and row['STYLE_NO'] == Style_No and row['ORDER_NO'] == Order_No: 
                                
                                row['CHALLAN_DATE'] = row['CHALLAN_DATE'].strftime('%a, %d-%b-%y')
                                dpr_actual.append(row)
                                
                                total_actual += row['TOTAL_QTY']
                                row['TOTAL_QTY'] = row['TOTAL_QTY']
                                
                        if len(dpr_actual) > 1:
                            
                            dpr_actual.append({
                                'CHALLAN_NO': '', 
                                'CHALLAN_DATE': 'TOTAL', 
                                'STYLE_NO': '', 
                                'ORDER_NO': '', 
                                'TOTAL_QTY': total_actual, 
                                'PROCESS': '', 
                                'U_ID': '', 
                                'SNO': ''
                            })
     
                    return JsonResponse(dpr_actual,safe=False)

            cursor.close()
            
        Intermediate_data = []
        
        for row in tableData:
            actual_qty = 0
            for item in oracle_data:
                if row['Style_No'] == item['STYLE_NO'] and row['Order_No'] == item['ORDER_NO'] and row['Process_Name'] == item['PROCESS']:
                    actual_qty += item['TOTAL_QTY']
                    
            row['Actual_Qty'] = actual_qty
        
            Intermediate_data.append(row)

        converted_data = []
        
        for row in Intermediate_data:
            is_exists = False
            for val in converted_data:
                if row['Buyer_Name'] == val['Buyer_Name'] and row['Order_No'] == val['Order_No'] and row['Style_No'] == val['Style_No']:
                    is_exists = True
                    # if row['Plan_Qty'] != None and row['Process_Name'] != None:
                    val['processNames'].append({
                        'Plan_Qty': row['Plan_Qty'],
                        'Actual_Qty': row['Actual_Qty'],
                        # 'Variance': row['Actual_Qty'] - row['Plan_Qty'],
                        'Variance': row['Actual_Qty'] - row['Plan_Qty'] if row['Plan_Qty'] else 0,
                        'Process_Name': row['Process_Name'],
                        'Process_Plan': row['Process_Plan'],
                        # 'Color_Combo': row['Color_Combo'],
                    })
                    
            if not is_exists:
                converted_data.append({
                    'Tna_Id': row['Tna_Id'],
                    'Is_Approved': row['Is_Approved'],
                    'Is_Reviewed': row['Is_Reviewed'],
                    'Delay_Days': row['Delay_Days'],
                    'Unit': row['Unit'],
                    'Buyer_Name': row['Buyer_Name'],
                    'Real_Name': row['Real_Name'],
                    'Style_No': row['Style_No'],
                    'Order_No': row['Order_No'],
                    'File_Handover_Date': row['File_Handover_Date'],
                    'Plan_Delivery_Date': row['Plan_Delivery_Date'],
                    'Comment': row['Comment'],
                    'Order_Qty': row['Order_Qty'],
                    'processNames': [{
                        'Plan_Qty': row['Plan_Qty'],
                        'Actual_Qty': row['Actual_Qty'],
                        'Variance': row['Actual_Qty'] - row['Plan_Qty'] if row['Plan_Qty'] else 0,
                        'Process_Name': row['Process_Name'],
                        'Process_Plan': row['Process_Plan'],
                        # 'Color_Combo': row['Color_Combo']
                    }],
                })
                
        formatted_rows = []

        for entry in converted_data:
            # Start with fixed fields
            base_row = [
                entry['Unit'],
                entry['Real_Name'],
                entry['Style_No'],
                entry['Order_No'],
                entry['File_Handover_Date'],
                entry['Plan_Delivery_Date'],
                entry['Comment'],
                entry['Order_Qty'],
            ]

            # Add each process as a [Plan_Qty, Actual_Qty, Variance] list
            for proc in entry['processNames']:
                process_row = [
                    proc['Plan_Qty'],
                    proc['Actual_Qty'],
                    proc['Variance'],
                ]
                base_row.append(process_row)

            # Append the complete row
            formatted_rows.append(base_row)
                
        if excel := request.GET.get('excel'):
            if excel == 'get_excel':
                formatted_rows_flat = []

                fixed_headers = ['Unit', 'Buyer', 'Style', 'Order No', 'File Handover Date',
                                'Plan Delivery Date', 'Order Qty']

                process_headers = [
                    'Cutting ( PCS )', 'Fabrication ( PCS )', 'Finishing ( PCS )',
                    'Packing ( PCS )', 'Comp emb ( PCS )', 'Adda work ( PCS )',
                    'Re-cutting ( PCS )', 'Half stitch ( PCS )'
                ]

                sub_headers = ['Plan', 'Actual', 'Variance']

                # === Header Rows ===
                header_row_1 = fixed_headers + process_headers * len(sub_headers)
                header_row_2 = [''] * len(fixed_headers) + sub_headers * len(process_headers)

                # Append headers to data
                formatted_rows_flat.append(header_row_1)
                formatted_rows_flat.append(header_row_2)

                # === Flatten Data Rows ===
                for entry in converted_data:
                    base_row = [
                        entry['Unit'],
                        entry['Real_Name'],
                        entry['Style_No'],
                        entry['Order_No'],
                        entry['File_Handover_Date'].strftime('%d-%b-%y'),
                        entry['Plan_Delivery_Date'].strftime('%d-%b-%y'),
                        entry['Order_Qty'],
                    ]

                    for proc in entry['processNames']:
                        base_row.extend([
                            proc['Plan_Qty'],
                            proc['Actual_Qty'],
                            proc['Variance'],
                        ])
                    formatted_rows_flat.append(base_row)

                # === Merge Cells for Header Groups ===
                merge_cells = {}

                # Merge fixed headers vertically (row 1 and 2)
                for i in range(len(fixed_headers)):
                    merge_cells[i] = [(1, 2)]

                # Merge each process header horizontally over 3 columns
                base_col = len(fixed_headers)
                for i in range(len(process_headers)):
                    start = base_col + i * len(sub_headers)
                    end = start + len(sub_headers) - 1
                    merge_cells[start] = [(1, 1)]  # Row 1, spanning 3 columns

                # === Export with both header rows included ===
                excel_buffer = Export_Excel(
                    formatted_rows_flat,             # <-- full data (header + subheader + rows)
                    header=header_row_1,            # <-- still needed (used for styling first row)
                    merge_cells=merge_cells
                )
                excel_buffer.seek(0)

                response = HttpResponse(
                    excel_buffer.getvalue(),
                    content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
                response['Content-Disposition'] = 'attachment; filename="production_tna_report.xlsx"'
                return response


        context = {
            "page_name": True,
            "main_buttons": True,
            "dropdown_buyers": dropdown_buyers,
            "unitName": unitName,
            "processName": processName,
            "tableData": converted_data,
        }
        return render(request, "production_pva.html", context)
    
    def post(self, request):
        
        row_buyer = request.POST.get('row-buyer') or ''
        row_style = request.POST.get('row-style') or ''
        row_order = request.POST.get('row-order') or ''
        comment = request.POST.get('comment-input') or ''
        userID = request.session.get('userid')
        today = datetime.datetime.now()
        
        buyers_list = row_buyer.split(',')
        styles_list = row_style.split(',')
        orders_list = row_order.split(',')
        comments_list = comment.split(',')
    
        with connection.cursor() as cursor:
                    
            for Buyer, Style, Order, Comment in zip_longest(
                    buyers_list, styles_list, orders_list, comments_list, fillvalue=None):
                
                if Comment:
                    sql_comment = f"""INSERT INTO Production_Plan_Comment(Buyer_Code, Style_No, Order_No, Comment_Date, Comment_By, Comment) 
                                                VALUES ('{Buyer}', '{Style}', '{Order}', '{today}', '{userID}', '{Comment}')"""
                    cursor.execute(sql_comment)
        
        return redirect(request.get_full_path())