from django.views import View
from django.shortcuts import render, redirect
from django.db import connection, transaction
from django.http import JsonResponse
from Database.models import *
from django.db.models import F
from datetime import datetime, date
from django.contrib import messages

class ProductionRcvSZView(View):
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
            
            if call:= request.GET.get('call'):
                if call == 'get_issue':
                    VendorCode = request.GET.get('VendorCode')
                    
                    # ---------------- [ Saved IssueNo ] ------------------------------
                    sql_issue = f""" select Issue_No from Production_Issue_SZ_Mt where Vendor_Code = '{VendorCode}' and Unit_Code IN ({unit_code_str}) and Active = 1 """
                    cursor.execute(sql_issue)
                    dropdown_issue = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    return JsonResponse(dropdown_issue,safe=False)
                
                elif call == 'get_input':
                    VendorCode = request.GET.get('VendorCode')
                    Issue_No = request.GET.get('Issue_No')
                    
                    if VendorCode and Issue_No:
                        sql_input = """ select Mt.Issue_Date, Mt.Unit_Code, U.Unit_Name, 
                                            CASE 
                                                WHEN Mt.Issue_Type = 'F' THEN 'FRESH'
                                                WHEN Mt.Issue_Type = 'A' THEN 'ALTER'
                                                ELSE 'NA'
                                            END AS Issue_Type, 
                                            Mt.Process_Id, P.Process_Type_Name AS Process_Name, Mt.Challan_Date, Mt.Challan_No, Mt.Style_No, Mt.Order_No 
                                            from Production_Issue_SZ_Mt Mt
                                            JOIN Unit U ON Mt.Unit_Code = U.Unit_Code
                                            JOIN ProcessType P ON Mt.Process_Id = P.Code_Id
                                            where 
                                                Vendor_Code = %s and Issue_No = %s """
                                                
                        cursor.execute(sql_input,(VendorCode, Issue_No))
                        input_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(input_data, safe=False)
                    
                elif call == 'get_data':
                    VendorCode = request.GET.get('VendorCode')
                    Issue_No = request.GET.get('Issue_No')
                    
                    if VendorCode and Issue_No :
                        # table_data = """ select Dt.Color, Dt.Size, Dt.Issue_Qty, Dt.Rate, Dt.Total_Amount, Dt.Tax_Perc, Dt.Net_Amount 
                        #                     from Production_Issue_SZ_Mt Mt
                        #                     JOIN Production_Issue_SZ_Dt Dt on Mt.Issue_No = Dt.Issue_No
                        #                     where Mt.Issue_No = %s """
                        
                        table_data = """ select Dt.Color, Dt.Size, Dt.Issue_Qty, Dt.Rate, Dt.Total_Amount, Dt.Tax_Perc, Dt.Net_Amount, 
                                            SUM(ISNULL(D.Rcv_Qty, 0)) as Rcv_Qty, Dt.Issue_Qty - SUM(ISNULL(D.Rcv_Qty, 0)) AS Bal_Qty
                                            from Production_Issue_SZ_Mt Mt
                                            JOIN Production_Issue_SZ_Dt Dt on Mt.Issue_No = Dt.Issue_No
											LEFT JOIN Production_Receive_SZ_Mt R ON Mt.Issue_No = R.Issue_No
											LEFT JOIN Production_Receive_SZ_Dt D ON R.Rcv_No = D.Rcv_No AND Dt.Color = D.Color and Dt.Size = D.Size
                                            where Mt.Issue_No = %s
											GROUP BY Dt.Color, Dt.Size, Dt.Issue_Qty, Dt.Rate, Dt.Total_Amount, Dt.Tax_Perc, Dt.Net_Amount """
                                            
                        cursor.execute(table_data,(Issue_No,))
                        data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(data, safe=False)
        
        context = {
            'base_rights': request.base_rights,
            'dropdown_vendor': dropdown_vendor,
            'show_input_block': True,
            'current_date': current_date,
            'dropdown_unit': dropdown_unit,
        }
        
        return render(request, 'production_receive_sz.html',context)
    
    def post(self, request):
        
        entry_by = request.session.get('userid')
        entry_on = datetime.now()

        row_count = int(request.POST.get('row_count'))
        
        rcv_no = request.POST.get('rcv_no')
        rcv_date = date.today()
        vendor_code = request.POST.get('vendor_code')
        issue_no = request.POST.get('issue_no')
        process = request.POST.get('process_id')
        rcv_type = request.POST.get('rcv_type')
        location = request.POST.get('location')
        rcv_challan = request.POST.get('rcv_challan')
        rcv_challan_date = request.POST.get('rcv_challan_date')
        style_no = request.POST.get('style_no')
        order_no = request.POST.get('order_no')
        bill_no = request.POST.get('bill_no')
        gate_no = request.POST.get('gate_no')
        remarks = request.POST.get('remarks')
        
        UnitName = request.POST.get('unit_name')

        total_rcv_qty = 0
        saved_flag = False

        # try:
        #     with transaction.atomic():  
        with connection.cursor() as cursor:
            if not rcv_no:
                # Auto-generate rcv_no
                cursor.execute(
                    "EXEC NEXT_PI_NO @UnitName = %s, @flag = %s, @table_name = %s",
                    [UnitName, 'RECEIVE', 'Production_Receive_SZ_Mt']
                )
                rcv_no = cursor.fetchone()[0]

                insert_mt = """
                    INSERT INTO Production_Receive_SZ_Mt(
                        Rcv_No, Rcv_Date, Vendor_Code, Issue_No, Process_Id, Rcv_Type,
                        Location, Rcv_Challan_No, Rcv_Challan_Date, Style_No, Order_No, Bill_No, Gate_No,
                        Remarks, Entry_by, Entry_On
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """

                cursor.execute(insert_mt, (
                    rcv_no, rcv_date, vendor_code, issue_no, process, rcv_type,
                    location, rcv_challan, rcv_challan_date, style_no, order_no, bill_no,
                    gate_no, remarks, entry_by, entry_on
                ))

            for i in range(row_count):
                color = request.POST.get(f'color_{i}')
                size = request.POST.get(f'size_{i}')
                rcv_qty = int(request.POST.get(f'rcv_qty_{i}')) if request.POST.get(f'rcv_qty_{i}') else None
                
                
                if color and size and rcv_qty:

                    total_rcv_qty += rcv_qty
                
                    insert_dt = """
                        INSERT INTO Production_Receive_SZ_Dt(
                            Rcv_No, Color, Size, Rcv_Qty, Entry_by, Entry_On
                        ) VALUES (%s, %s, %s, %s, %s, %s)
                    """
                    cursor.execute(insert_dt, (
                        rcv_no, color, size, rcv_qty, entry_by, entry_on
                    ))

            update_mt = """
                UPDATE Production_Receive_SZ_Mt
                SET Total_Rcv_Qty = %s
                WHERE Rcv_No = %s
            """
            cursor.execute(update_mt, (total_rcv_qty, rcv_no))
            saved_flag = True

        # except Exception as e:
        #     messages.error(request, f'An error occurred while saving data: {str(e)}')
        #     saved_flag = False

        if saved_flag:
            messages.success(request, f'Rcv No {rcv_no} has been Generated')
            
        return redirect('ProductionRcvPage')