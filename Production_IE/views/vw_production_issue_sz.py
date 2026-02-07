from django.views import View
from django.shortcuts import render, redirect
from Database.models import *
from django.db.models import F
from django.db import connection, transaction
from django.http import JsonResponse
from datetime import datetime, date
from django.contrib import messages

class ProductionIssueView(View):
    def get(self, request):
        
        dropdown_unit = GlobalPermissions.objects.filter(deleted = False, perm_type = "Unit", user_id = request.session.get('userid')).values("unit_code",unit_name=F('unit_code__unit_name')).order_by('unit_code__unit_name')
        current_date = date.today()
        
        unit_code_list = [row['unit_code'] for row in dropdown_unit]
        unit_code_str = ','.join([f"'{code}'" for code in unit_code_list])

        with connection.cursor() as cursor:
            
            # ---------------- [ Vendor Dropdown ] ----------------------------------
            sql_vendor = """ select VENDOR_CODE, VENDOR_NAME, ALTER_VENDOR_NAME, VENDOR_GROUP 
                                from appsdata.dbo.APVENDOR_MT 
                                    where VEN_ACTIVE = 'Y' AND VENDOR_GROUP IN ('OH-WORK','INH-WORK','PR-WORK') """
            cursor.execute(sql_vendor)
            dropdown_vendor = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]


            # ---------------- [ Dropdown Styles ] -----------------------------------
            sql_style = """ select TRIM(BUYER_CODE) as BUYER_CODE, STYLE_NO, ORDER_NO from appsdata.dbo.order_st_mt where SHIPPED_STATUS = 'I' """
            cursor.execute(sql_style)
            dropdown_style = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]


            # ---------------- [ Dropdown Processes ] ------------------------------------
            sql_process = """ select Code_Id, Process_Type_Name from ProcessType WHERE Process_Type = 'PRODUCTION' AND ACTIVE = 1 ORDER BY Seq_No """
            cursor.execute(sql_process)
            dropdown_process = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

            
            # ------------------------------------- [ Ajax for selected Order & Buyer ] ---------------------
            if call:= request.GET.get('call'):
                if call == 'get_data':
                    
                    StyleNo = request.GET.get('StyleNo')
                    OrderNo = request.GET.get('OrderNo')
                    IssueType = request.GET.get('IssueType')
                    Process = request.GET.get('Process')
                    ColorCombo = request.GET.get('ColorCombo') or None
                    RcvCode = request.GET.get('RcvCode') or None
                    
                    if StyleNo and OrderNo:
                        
                        # fetch = """ SELECT D.STYLE_NO, D.ORDER_NO, D.SIZE1, D.COLOR_COMBO, SUM(D.ADJ_QUANTITY) AS QTY,
                        #                 ISNULL(SUM(Issued.Issue_Qty), 0) AS Issued_Qty,
                        #                 ISNULL(SUM(Returned.Rcv_Qty), 0) AS Rcv_Qty,

                        #                 SUM(D.ADJ_QUANTITY) - ISNULL(SUM(Issued.Issue_Qty), 0) + ISNULL(SUM(Returned.Rcv_Qty), 0) AS Balance_Qty
                        #             FROM appsdata.dbo.ORDER_DT  AS D

                        #             /* ───────────────────────── quantities issued out ───────────────────── */
                        #             LEFT JOIN (
                        #                 SELECT
                        #                     Mt.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS  AS STYLE_NO,
                        #                     Mt.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS  AS ORDER_NO,
                        #                     Dt.Size AS SIZE1,
                        #                     Dt.Color AS COLOR_COMBO,
                        #                     SUM(CAST(Dt.Issue_Qty AS INT)) AS Issue_Qty
                        #                 FROM Production_Issue_SZ_Mt AS Mt
                        #                 JOIN Production_Issue_SZ_Dt AS Dt ON Dt.Issue_No = Mt.Issue_No
                        #                 WHERE Mt.Issue_Type =  %s
                        #                 AND Mt.Process_Id =  %s
                        #                 GROUP BY Mt.Style_No, Mt.Order_No, Dt.Size, Dt.Color
                        #             ) AS Issued
                        #             ON  D.STYLE_NO = Issued.STYLE_NO
                        #             AND D.ORDER_NO = Issued.ORDER_NO
                        #             AND D.SIZE1 COLLATE SQL_Latin1_General_CP1_CI_AS = Issued.SIZE1
                        #             AND D.COLOR_COMBO COLLATE SQL_Latin1_General_CP1_CI_AS = Issued.COLOR_COMBO

                        #             /* ───────────────────────── quantities returned ─────────────────────── */
                        #             LEFT JOIN (
                        #                 SELECT
                        #                     Mt.Style_No  COLLATE SQL_Latin1_General_CP1_CI_AS AS STYLE_NO,
                        #                     Mt.Order_No  COLLATE SQL_Latin1_General_CP1_CI_AS AS ORDER_NO,
                        #                     Dt.Size AS SIZE1,
                        #                     Dt.Color AS COLOR_COMBO,
                        #                     SUM(CAST(Dt.Rcv_Qty AS INT)) AS Rcv_Qty
                        #                 FROM Production_Receive_SZ_Mt AS Mt
                        #                 JOIN Production_Receive_SZ_Dt AS Dt ON Dt.Rcv_No = Mt.Rcv_No
                        #                 JOIN  Production_Issue_SZ_Mt  AS It  ON It.Issue_No = Mt.Issue_No
                        #                 WHERE Mt.Rcv_Type = 'R'    
                        #                 AND Mt.Process_Id =  %s
                        #                 AND It.Issue_Type = %s
                        #                 AND Mt.Rcv_No = %s
                        #                 GROUP BY Mt.Style_No, Mt.Order_No, Dt.Size, Dt.Color
                        #             ) AS Returned
                        #             ON  D.STYLE_NO = Returned.STYLE_NO
                        #             AND D.ORDER_NO = Returned.ORDER_NO
                        #             AND D.SIZE1 COLLATE SQL_Latin1_General_CP1_CI_AS = Returned.SIZE1
                        #             AND D.COLOR_COMBO COLLATE SQL_Latin1_General_CP1_CI_AS = Returned.COLOR_COMBO
                                    
                        #             WHERE D.ORDER_NO  =  %s
                        #             AND D.STYLE_NO  =  %s
                        #             AND ( %s IS NULL OR D.COLOR_COMBO = %s )
                        #             GROUP BY
                        #                 D.STYLE_NO,
                        #                 D.ORDER_NO,
                        #                 D.SIZE1,
                        #                 D.COLOR_COMBO
                        #             ORDER BY
                        #                 D.COLOR_COMBO """
                        
                        fetch = """ SELECT D.STYLE_NO, D.ORDER_NO, D.SIZE1, D.COLOR_COMBO, SUM(D.ADJ_QUANTITY) AS QTY,
                                        ISNULL(Issued.Issue_Qty, 0) AS Issued_Qty,
                                        ISNULL(SUM(Returned.Rcv_Qty), 0) AS Rcv_Qty,

                                        -- SUM(D.ADJ_QUANTITY) - ISNULL(SUM(Issued.Issue_Qty), 0) + ISNULL(SUM(Returned.Rcv_Qty), 0) AS Balance_Qty
										SUM(D.ADJ_QUANTITY) - ISNULL(Issued.Issue_Qty, 0) + ISNULL(SUM(Returned.Rcv_Qty), 0) AS Balance_Qty
                                    FROM appsdata.dbo.ORDER_DT  AS D

                                    /* ───────────────────────── quantities issued out ───────────────────── */
                                    LEFT JOIN (
                                        SELECT
                                            Mt.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS  AS STYLE_NO,
                                            Mt.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS  AS ORDER_NO,
                                            Dt.Size AS SIZE1,
                                            Dt.Color AS COLOR_COMBO,
                                            SUM(CAST(Dt.Issue_Qty AS INT)) AS Issue_Qty
                                        FROM Production_Issue_SZ_Mt AS Mt
                                        JOIN Production_Issue_SZ_Dt AS Dt ON Dt.Issue_No = Mt.Issue_No
                                        WHERE Mt.Issue_Type =  %s
                                        AND Mt.Process_Id =  %s
                                        GROUP BY Mt.Style_No, Mt.Order_No, Dt.Size, Dt.Color
                                    ) AS Issued
                                    ON  D.STYLE_NO = Issued.STYLE_NO
                                    AND D.ORDER_NO = Issued.ORDER_NO
                                    AND D.SIZE1 COLLATE SQL_Latin1_General_CP1_CI_AS = Issued.SIZE1
                                    AND D.COLOR_COMBO COLLATE SQL_Latin1_General_CP1_CI_AS = Issued.COLOR_COMBO

                                    /* ───────────────────────── quantities returned ─────────────────────── */
                                    LEFT JOIN (
                                        SELECT
                                            Mt.Style_No  COLLATE SQL_Latin1_General_CP1_CI_AS AS STYLE_NO,
                                            Mt.Order_No  COLLATE SQL_Latin1_General_CP1_CI_AS AS ORDER_NO,
                                            Dt.Size AS SIZE1,
                                            Dt.Color AS COLOR_COMBO,
                                            SUM(CAST(Dt.Rcv_Qty AS INT)) AS Rcv_Qty
                                        FROM Production_Receive_SZ_Mt AS Mt
                                        JOIN Production_Receive_SZ_Dt AS Dt ON Dt.Rcv_No = Mt.Rcv_No
                                        JOIN  Production_Issue_SZ_Mt  AS It  ON It.Issue_No = Mt.Issue_No
                                        WHERE Mt.Rcv_Type = 'R'    
                                        AND Mt.Process_Id =  %s
                                        AND It.Issue_Type = %s
                                        AND Mt.Rcv_No = %s
                                        GROUP BY Mt.Style_No, Mt.Order_No, Dt.Size, Dt.Color
                                    ) AS Returned
                                    ON  D.STYLE_NO = Returned.STYLE_NO
                                    AND D.ORDER_NO = Returned.ORDER_NO
                                    AND D.SIZE1 COLLATE SQL_Latin1_General_CP1_CI_AS = Returned.SIZE1
                                    AND D.COLOR_COMBO COLLATE SQL_Latin1_General_CP1_CI_AS = Returned.COLOR_COMBO
                                    
                                    WHERE D.ORDER_NO  =  %s
                                    AND D.STYLE_NO  =  %s
                                    AND ( %s IS NULL OR D.COLOR_COMBO = %s )
                                    GROUP BY
                                        D.STYLE_NO,
                                        D.ORDER_NO,
                                        D.SIZE1,
                                        D.COLOR_COMBO,
										Issued.Issue_Qty
                                    ORDER BY
                                        D.COLOR_COMBO """
                                        
                        cursor.execute(fetch, (IssueType, Process, Process, IssueType, RcvCode, OrderNo, StyleNo, ColorCombo, ColorCombo))
                        SizeWise_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(SizeWise_data, safe=False)
                    
                elif call == 'get_order':
                    if StyleNo := request.GET.get('StyleNo'):
                        
                        sql_order = """ select ORDER_NO from appsdata.dbo.order_st_mt where STYLE_NO = %s """
                        cursor.execute(sql_order,(StyleNo,))
                        dropdown_order = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(dropdown_order,safe=False)
                    
                elif call == 'get_issue':
                    UnitCode = request.GET.get('UnitCode')
                    StyleNo = request.GET.get('StyleNo')
                    OrderNo = request.GET.get('OrderNo')
                    
                    if UnitCode:                       
                        # sql_issue = f""" select Issue_No from Production_Issue_SZ_Mt where Unit_Code IN ({unit_code_str}) and Active = 1 """
                        sql_issue = """ select Issue_No from Production_Issue_SZ_Mt where Unit_Code = %s and Active = 1 """
                        cursor.execute(sql_issue, (UnitCode, ))
                        dropdown_issue = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        # sql_rcv = """ select Rcv_No from Production_Receive_SZ_Mt where Rcv_Type = 'R' and Active = 1 and Location = %s and Style_No = %s and Order_No = %s """
                        # cursor.execute(sql_rcv, (UnitCode, StyleNo, OrderNo))
                        # dropdown_rcv = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        # context = { 'dropdown_issue': dropdown_issue, 'dropdown_rcv' : dropdown_rcv }
                        context = { 'dropdown_issue': dropdown_issue }
                        
                        return JsonResponse(context,safe=False)
                        
                elif call == 'get_buyer':
                    StyleNo = request.GET.get('StyleNo')
                    OrderNo = request.GET.get('OrderNo')
                    
                    if StyleNo and OrderNo :
                        sql_buyer = """ select TRIM(O.BUYER_CODE) as BUYER_CODE, BUYER_NAME
                                            from appsdata.dbo.order_st_mt O
                                            JOIN BUYER_MT B ON TRIM(O.BUYER_CODE) COLLATE SQL_Latin1_General_CP1_CI_AS = B.APP_BUYER_CODE COLLATE SQL_Latin1_General_CP1_CI_AS
                                            where STYLE_NO = %s AND ORDER_NO = %s """
                                            
                        cursor.execute(sql_buyer, (StyleNo, OrderNo))
                        dropdown_buyer = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        sql_qty = """ select SUM(ADJ_QUANTITY) as Order_Qty from appsdata.dbo.ORDER_DT WHERE STYLE_NO = %s AND ORDER_NO = %s """
                        cursor.execute(sql_qty, (StyleNo, OrderNo))
                        order_qty = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        sql_color = """ select DISTINCT COLOR_COMBO from appsdata.dbo.ORDER_DT WHERE STYLE_NO = %s AND ORDER_NO = %s Order By COLOR_COMBO """
                        cursor.execute(sql_color, (StyleNo, OrderNo))
                        dropdown_color = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        
                        sql_rcv = """ select Rcv_No from Production_Receive_SZ_Mt where Rcv_Type = 'R' and Active = 1 and Style_No = %s and Order_No = %s """
                        cursor.execute(sql_rcv, (StyleNo, OrderNo))
                        dropdown_rcv = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        context = { 'dropdown_buyer': dropdown_buyer,  'order_qty' : order_qty, 'dropdown_color' : dropdown_color, 'dropdown_rcv': dropdown_rcv }
                        
                        return JsonResponse(context,safe=False)
                    
                elif call == 'input_data':
                    issue_no = request.GET.get('issue_no')
                    
                    if issue_no :
                        
                        sql_fetch = """ select Mt.*, Dt.Color, Dt.Size, Dt.Qty, Dt.Qty - Dt.Issue_Qty as Bal_Qty, Dt.Issue_Qty, Dt.Rate, 
                                            Dt.Tax_Perc, Dt.Total_Amount, Dt.Net_Amount, Dt.Active from Production_Issue_SZ_Mt Mt
                                            JOIN Production_Issue_SZ_Dt Dt ON  Mt.Issue_No = Dt.Issue_No
                                            where Mt.Issue_No = %s """
                        cursor.execute(sql_fetch, (issue_no, ))
                        fetch_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        
                        result = []
                        for row in fetch_data:
                            is_exists = False
                            for item in result:
                                if row['Issue_No'] == item['Issue_No']:
                                    item['Details'].append({
                                        'Color' : row['Color'],
                                        'Size' : row['Size'],
                                        'Qty' : row['Qty'],
                                        'Bal_Qty' : row['Bal_Qty'],
                                        'Issue_Qty' : row['Issue_Qty'],
                                        'Rate' : row['Rate'],
                                        'Tax_Perc' : row['Tax_Perc'],
                                        'Total_Amount' : row['Total_Amount'],
                                        'Net_Amount' : row['Net_Amount'],
                                        'Active' : row['Active']
                                    })
                                    is_exists = True
                                    break
                            if not is_exists:
                                result.append({
                                    'Issue_No': row['Issue_No'],
                                    'Issue_Date': row['Issue_Date'],
                                    'Unit_Code': row['Unit_Code'],
                                    'Vendor_Code': row['Vendor_Code'],
                                    'Issue_Type': row['Issue_Type'],
                                    'Process_Id': row['Process_Id'],
                                    'Challan_Date': row['Challan_Date'],
                                    'Challan_No': row['Challan_No'],
                                    'EWayBill_No': row['EWayBill_No'],
                                    'Style_No': row['Style_No'],
                                    'Details' : [{
                                        'Color' : row['Color'],
                                        'Size' : row['Size'],
                                        'Qty' : row['Qty'],
                                        'Bal_Qty' : row['Bal_Qty'],
                                        'Issue_Qty' : row['Issue_Qty'],
                                        'Rate' : row['Rate'],
                                        'Tax_Perc' : row['Tax_Perc'],
                                        'Total_Amount' : row['Total_Amount'],
                                        'Net_Amount' : row['Net_Amount'],
                                        'Active' : row['Active']
                                    }]
                                })
                        
                        return JsonResponse(result, safe=False)
        
        context = {
            "show_input_block": True,
            'dropdown_unit': dropdown_unit,
            'dropdown_vendor': dropdown_vendor,
            'dropdown_style': dropdown_style,
            'dropdown_process': dropdown_process,
            'base_rights': request.base_rights,
            'current_date': current_date,
        }
        
        return render(request, 'production_issue_sz.html', context)
    
    
    def post(self, request):
        entry_by = request.session.get('userid')
        entry_on = datetime.now()

        row_count = int(request.POST.get('row_count'))
        # issue_no = request.POST.get('issue_no')
        issue_no = None

        issue_date = request.POST.get('issue_date')
        unit_code = request.POST.get('unit_code')
        vendor_code = request.POST.get('vendor_code')
        issue_type = request.POST.get('issue_type')
        process = request.POST.get('process')
        Eway_bill = request.POST.get('Eway_bill')
        rcv_code = request.POST.get('rcv_code') or None
        challan_date_str = request.POST.get('challan_date')  # e.g., '2025-06-19'

        if challan_date_str:
            challan_date = datetime.strptime(challan_date_str, "%Y-%m-%d").date()
            today = datetime.today().date()

            if challan_date > today:
                # Challan date is in the future - raise error or handle appropriately
                messages.error(request, "Challan date cannot be in the future.")
                return redirect('your_view_name')  # Replace with your actual view name

        challan_no = request.POST.get('challan_no')

        buyer_code = request.POST.get('buyer_code')
        style_no = request.POST.get('style_no')
        order_no = request.POST.get('order_no')
        order_qty = request.POST.get('order_qty')
        UnitName = request.POST.get('unit_name').strip()

        total_issue_qty = 0
        total_amount = 0
        total_net = 0
        save_flag = False

        try:
            with transaction.atomic():
                with connection.cursor() as cursor:
                    if not issue_no:
                        # Auto-generate Issue_No
                        cursor.execute("EXEC NEXT_PI_NO @UnitName = %s, @flag = %s, @table_name = %s ", [UnitName, 'ISSUE', 'Production_Issue_SZ_Mt'])
                        issue_no = cursor.fetchone()[0]

                        # Insert into master
                        insert_mt = """
                            INSERT INTO Production_Issue_SZ_Mt
                            (Issue_Date, Issue_No, Unit_Code, Vendor_Code, Buyer_Code, Style_No, EWayBill_No,
                            Order_No, Order_Qty, Issue_Type, Process_Id, Challan_Date, Challan_No, Rcv_No, Entry_by, Entry_On)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """
                        cursor.execute(insert_mt, (
                            issue_date, issue_no, unit_code, vendor_code, buyer_code,
                            style_no, Eway_bill, order_no, order_qty, issue_type, process,
                            challan_date, challan_no, rcv_code, entry_by, entry_on
                        ))

                        # Insert detail rows
                        for i in range(row_count):
                            color = request.POST.get(f'color_{i}')
                            size = request.POST.get(f'size_{i}')
                            qty = request.POST.get(f'qty_{i}')
                            issue_qty = request.POST.get(f'issue_qty_{i}')
                            rate = request.POST.get(f'rate_{i}') or 0.0
                            tax_perc = request.POST.get(f'tax_{i}') or 0.0
                            amount = request.POST.get(f'total_amount_{i}') or 0.0
                            net_amount = request.POST.get(f'net_amount_{i}') or 0.0
                            active = 1 if request.POST.get(f'active_{i}') else 0

                            if qty and rate and tax_perc and issue_qty:
                                
                                # Convert to correct types
                                issue_qty = int(issue_qty)
                                amount = float(amount)
                                net_amount = float(net_amount)

                                total_issue_qty += issue_qty
                                total_amount += amount
                                total_net += net_amount
                                
                                insert_dt = """
                                    INSERT INTO Production_Issue_SZ_Dt
                                    (Issue_No, Color, Size, Qty, Issue_Qty, Rate, Total_Amount, Tax_Perc,
                                    Net_Amount, Active, Entry_by, Entry_On)
                                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                                """
                                cursor.execute(insert_dt, (
                                    issue_no, color, size, qty, issue_qty, rate,
                                    amount, tax_perc, net_amount, active, entry_by, entry_on
                                ))

                        # Update master total
                        update_mt = """
                            UPDATE Production_Issue_SZ_Mt
                            SET Total_Issue_Qty = %s, Total_Amount = %s, Net_Amount = %s
                            WHERE Issue_No = %s
                        """
                        cursor.execute(update_mt, (total_issue_qty, total_amount, total_net, issue_no))

                        save_flag = True

        except Exception as e:
            messages.warning(request, f'Failed to save data: {str(e)}')

        if save_flag:
            messages.success(request, f'Issue No {issue_no} has been Generated')

        return redirect('ProductionIssuePage')