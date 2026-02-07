from django.views import View
from django.shortcuts import render, redirect
from django.db import connection, connections
from datetime import datetime , timedelta, date
from Database.models import *
from django.db.models import F
from django.http import JsonResponse
from UserInterface.utils import Export_Excel
from django.http import HttpResponse
from decimal import Decimal
from django.contrib import messages


class SampleInquiryReportView(View):
    
    def get(self,request):
        
        currentdate = datetime.now().date()
        
        today = datetime.today()
        
        if today.month < 4:
            start_year = today.year - 1
        else:
            start_year = today.year

        from_date = request.GET.get('from_date') or datetime(start_year, 4, 1).date()
        to_date = request.GET.get('to_date') or datetime.now().date()
        
        # from_date = request.GET.get('from_date') or datetime.now().date() - timedelta(30)
        # to_date = request.GET.get('to_date') or datetime.now().date()
        buyer = request.GET.get('buyer_code')
        style = request.GET.get('style_no')
        currenttime = datetime.now()
        entry_by = request.session.get('userid')
        
        rights_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code__app_buyer_code")
        rights_buyer = tuple([row['buyer_code__app_buyer_code'] for row in rights_buyer])
        rights_buyer_str = ",".join([f"'{buyer}'" for buyer in rights_buyer])
        
        dropdown_buyers = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values(apps_buyer_code = F("buyer_code__app_buyer_code"),buyer_name =F("buyer_code__buyer_name")).order_by('buyer_name')
        
        if call:= request.GET.get('call'):
            if call == 'get_style':
                selectedBuyer = request.GET.get('buyer')
                
                if selectedBuyer:
                    
                    dropdown_styles = list(Design.objects.filter(is_selected = True, is_deleted = False, buyer_code__app_buyer_code = selectedBuyer).values('style_no'))
                    return JsonResponse(dropdown_styles,safe=False)
                
                else:
                    return JsonResponse([],safe=False)
                
            elif call == 'get_quotation':
                Selected_INQ_Code = request.GET.get('INQ_Code')
                
                if Selected_INQ_Code:
                    
                    with connection.cursor() as cursor:
                        
                        fetch_quotation = """ select * from Sample_Inquiry_Dt where INQ_Code = %s Order by Quotation_Count """                        
                        cursor.execute(fetch_quotation,(Selected_INQ_Code,))
                        saved_quotation = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        fetch_fab_dtls = """ select * from Sample_Inquiry_Fabric_Dt where INQ_Code = %s """
                        cursor.execute(fetch_fab_dtls,(Selected_INQ_Code,))
                        saved_fabric = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()
                        
                        context = {
                            'saved_quotation': saved_quotation,
                            'saved_fabric': saved_fabric,
                        }
                        
                        return JsonResponse(context,safe=False)
                    
                else:
                    return JsonResponse([],safe=False)
                
            elif call == 'get_remarks':
                inq_code = request.GET.get('inq_code')
                
                if inq_code:
                    
                    with connection.cursor() as cursor:
                        
                        fetch = """ select * from Sample_Inquiry_Dt where INQ_Code = %s and Remarks is not null and Remarks <> '' """
                        cursor.execute(fetch,(inq_code,))
                        remarks = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()
                        
                        return JsonResponse(remarks,safe=False)
                    
                else:
                    return JsonResponse([],safe=False)
                
            elif call == 'get_data':
                inqCode = request.GET.get('inqCode')
                
                if inqCode:
                    with connection.cursor() as cursor:
                        
                        drop_dtl = """ select * from Sample_Inquiry_Mt where INQ_Code = %s and Is_Drop = 0  """
                        cursor.execute(drop_dtl,(inqCode,))
                        is_drop = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                        
                        if is_drop:
                            
                            update = """ update Sample_Inquiry_Mt set Is_Drop = 1, Drop_On = %s, Drop_by = %s where INQ_Code = %s """
                            cursor.execute(update,(currenttime,entry_by,inqCode))
                            
                            cursor.close()
                            
                            msg = f'{inqCode} is Dropped Successfully'
                            
                            context = { 'msg': msg , 'Status': 1 }
                            
                            return JsonResponse(context,safe=False)
                        
                        else:
                            msg = "INQ Code is already Dropped or Doesn't Exists"
                            context = { 'msg': msg, 'Status': 0 }
                            return JsonResponse(context,safe=False)
                else:
                    return JsonResponse([],safe=False)
                
        with connections['ORACLE'].cursor() as cursor:
            
            sql_7 = """ SELECT 
                                ORDER_NO, 
                                TRIM(BUYER_CODE) AS BUYER_CODE, 
                                STYLE_NO
                            FROM 
                                order_st_mt
                            WHERE 
                                ORDER_NO LIKE '%ISH/F-38/%' 
                                AND SHIPPED_STATUS = 'I'
                            ORDER BY 
                                TO_NUMBER(
                                    SUBSTR(
                                        ORDER_NO, 
                                        INSTR(ORDER_NO, '/', -1) + 1
                                    )
                                )
                            """
                            
            cursor.execute(sql_7)
            dropdown_orderNo = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
        with connection.cursor() as cursor:
            
            # sql_7 = """ SELECT ORDER_NO, TRIM(BUYER_CODE) as BUYER_CODE , STYLE_NO
            #                 FROM appsdata.dbo.order_st_mt
            #                 WHERE ORDER_NO LIKE '%ISH/F-38/%' and SHIPPED_STATUS = 'I'
            #                 ORDER BY CAST(RIGHT(ORDER_NO, CHARINDEX('/', REVERSE(ORDER_NO)) - 1) AS NUMERIC) """
                            
            # cursor.execute(sql_7)
            # dropdown_orderNo = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]

            fetch_record = f""" SELECT mt.*,D.Final_Garment_Pic
                                , B.Buyer_Name,B.Currecy_code
                                ,O.Order_Group_Name, Dt.Quotation_Count, Dt.Buyer_Price, Dt.Cost_Price, Dt.ISHMAN_Price, Dt.Closed_Price,
                                Dt.Closed_Date,ISNULL( Dt.Closed_Status,0) as Closed_Status,
                                V1.VENDOR_NAME AS SHELL_VENDOR_NAME, V2.VENDOR_NAME AS LINING_VENDOR_NAME, E1.EmpName as Entry_Person
                                ,E2.EmpName as Merchant_Name
                                FROM Sample_Inquiry_Mt mt
                                JOIN Buyer_Mt B ON mt.Buyer_Code = B.App_Buyer_Code
                                JOIN EmployeeDetails E1 ON mt.Entry_by = E1.EmpCode
                                JOIN EmployeeDetails E2 ON mt.Merchant_Code = E2.EmpCode
                                JOIN OrderGroup O on mt.Order_Group = O.Order_Group_Code
                                LEFT JOIN Design_Dt D on mt.Dev_Code = D.Dev_Code
                                left JOIN appsdata.dbo.APVENDOR_MT V1 ON mt.Shell_Vendor COLLATE SQL_Latin1_General_CP1_CI_AS = V1.VENDOR_CODE COLLATE SQL_Latin1_General_CP1_CI_AS
                                left JOIN appsdata.dbo.APVENDOR_MT V2 ON mt.Lining_Vendor COLLATE SQL_Latin1_General_CP1_CI_AS = V2.VENDOR_CODE COLLATE SQL_Latin1_General_CP1_CI_AS
                                LEFT JOIN Sample_Inquiry_Dt Dt
                                    ON mt.INQ_Code = Dt.INQ_Code
                                    AND Dt.Entry_On = (
                                        SELECT MAX(Entry_On) FROM Sample_Inquiry_Dt WHERE INQ_Code = mt.INQ_Code )
                                WHERE CAST(mt.Entry_On AS DATE) BETWEEN '{from_date}' AND '{to_date}'
                                AND (
                                    ('{buyer}' IS NOT NULL AND '{buyer}' <> '' AND mt.Buyer_Code = '{buyer}')
                                    OR 
                                    ('{buyer}' IS NULL OR '{buyer}' = '' AND mt.Buyer_Code IN ({rights_buyer_str}))
                                )
                                ---AND (('{buyer}' IS NULL OR '{buyer}' = '') OR mt.Buyer_Code = '{buyer}')
                                AND (('{style}' IS NULL OR '{style}' = '') OR mt.Style_No = '{style}')  """
                                    
            cursor.execute(fetch_record)
            report_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
            
            if fetch:= request.GET.get('call'):
                if fetch == 'get_excel':
                    target = request.GET.get('type')
                    if target == 'Management':
                        img_max_size = (200, 200)
                        cell_height = 200
                        cell_width = 70
                    elif target == 'Yourself':
                        img_max_size = (90, 90)
                        cell_height = 80
                        cell_width = 30
                    try:
                        
                        # headers = [list(row.keys()) for row in report_data][0]  # For Full Data To Export In Excel 
                        # datas = [list(row.values()) for row in report_data] # For Full Data To Export In Excel
                        
                        headers = ['INQ Code', 'Dev Code', 'Buyer Name', 'Style No', 'Final Garment Picture', 'Order No', 'Order Date', 'Ex-Factory', 'Currency', 'Buyer Price', 'Cost Price', 
                                        'ISHMAN Price', 'Closed Price','Closed Date', 'Closed Status', 'Order Qty', 'Order Group', 'Shell Fab Qlty', 
                                            'Shell Avg', 'Shell Width', 'Shell Price', 'SHELL VENDOR NAME', 'Lining Fab Qlty', 'Lining Avg', 
                                                'Lining Width', 'Lining Price', 'LINING VENDOR NAME', 'Designers', 'Merchant','Entry On', 'Entry by']
                        
                        img_index = [4]  # Adjust indexes to match your image columns

                        datas = [[row['INQ_Code'],row['Dev_Code'],row['Buyer_Name'],row['Style_No'],row['Final_Garment_Pic'],row['Order_No'], row['Order_Rcv_Date'], row['Ex_Factory_Date'], row['Currecy_code'],
                                      row['Buyer_Price'],row['Cost_Price'],row['ISHMAN_Price'],row['Closed_Price'],row['Closed_Date'],'Closed' if row['Closed_Status'] else 'Dropped',
                                    row['Order_Qty'],row['Order_Group_Name'],row['Shell_Fab_Qlty'],row['Shell_Avg'],row['Shell_Width'],row['Shell_Price'],
                                    row['SHELL_VENDOR_NAME'],row['Lining_Fab_Qlty'],row['Lining_Avg'],row['Lining_Width'],row['Lining_Price'],
                                    row['LINING_VENDOR_NAME'],row['Designers'],row['Merchant_Name'],row['Entry_On'],row['Entry_Person']] for row in report_data]
                        
                        # # 👉 Assign the return value to excel_buffer
                        excel_buffer = Export_Excel(datas, headers, image_indixes= img_index, max_size = img_max_size, img_cell_width = cell_width, img_cell_height = cell_height)
                        excel_buffer.seek(0)

                        response = HttpResponse(
                            excel_buffer.getvalue(),
                            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                        )
                        response['Content-Disposition'] = 'attachment; filename="inquiry_report.xlsx"'
                        return response

                    except Exception as e:
                        return JsonResponse({"error": str(e)})
        
        with connections['ORACLE'].cursor() as cursor:
            for row in report_data:
                order_no = row['Order_No'] 

                if order_no:
                    order_no_list = [item.strip() for item in order_no.split(',')]  # remove spaces if any

                    order_no_str = ','.join(f"'{item}'" for item in order_no_list)

                    item_sql = f"""
                        SELECT DISTINCT A.ORDER_NO, 
                                        A.order_color AS COLOR_COMBO
                        FROM MERCH_ORDER_COLOR_SIZE_AVG_DT A
                        JOIN ORDER_ST_MT S ON A.STYLE_NO = S.STYLE_NO AND A.ORDER_NO = S.ORDER_NO
                        WHERE A.ORDER_NO IN ({order_no_str})
                    """
                    cursor.execute(item_sql)
                    
                    cols = [c[0] for c in cursor.description]
                    ItemCode = [dict(zip(cols, db_row)) for db_row in cursor.fetchall()]

                    # ---- flatten + quote ----
                    colours = [
                        c.strip()
                        for item in ItemCode
                        for c in item['COLOR_COMBO'].split(',')
                        if c.strip()
                    ]
                    row['APPS_COLOR'] = ','.join(f"{c}" for c in colours)

        search_indices = list(range(36))
                                
        context = {
            'base_rights': request.base_rights,
            'from_date': from_date,
            'to_date':to_date,
            'main_buttons':True,
            'report_data': report_data,
            'search_indices': search_indices,
            'dropdown_buyers': dropdown_buyers,
            'dropdown_orderNo': dropdown_orderNo,
            'currentdate': currentdate,
        }
                          
        return render(request,'reports/sample_inquiry_report.html',context)
    
    
    
    def post(self, request):
        count = int(request.POST.get('count'))
        save_flag = False
        error_flag = False

        entry_on = datetime.now()
        entry_by = request.session.get('userid')

        with connection.cursor() as cursor:
            for i in range(count):
                order_no_list = request.POST.getlist(f'order_no_{i+1}')
                inq_code = request.POST.get(f'inq_code_{i+1}')
                rcv_date = request.POST.get(f'rcv_date_{i+1}') or None
                ex_factory = request.POST.get(f'ex_factory_{i+1}') or None

                print('ex_factory', ex_factory)

                new_orders = [o.strip() for o in order_no_list if o.strip()]
                order_no_combined = ''

                if new_orders or rcv_date or ex_factory:
                    print('Entered update condition')

                    if new_orders:
                        print('Updating Order_No')

                        # Get existing Order_No
                        cursor.execute("SELECT Order_No FROM Sample_Inquiry_Mt WHERE INQ_Code = %s", [inq_code])
                        row = cursor.fetchone()
                        existing_orders = row[0] if row and row[0] else ""

                        existing_orders_set = set(o.strip() for o in existing_orders.split(',') if o.strip())
                        new_orders_set = set(new_orders)

                        combined_orders_set = existing_orders_set.union(new_orders_set)
                        order_no_combined = ','.join(sorted(combined_orders_set))

                        # Update Order_No in both tables
                        update = """UPDATE Sample_Inquiry_Mt SET Order_No = %s WHERE INQ_Code = %s"""
                        cursor.execute(update, (order_no_combined, inq_code))

                        update_fit = """UPDATE Tna_Mt SET Order_No = %s WHERE INQ_Code = %s"""
                        cursor.execute(update_fit, (order_no_combined, inq_code))

                        save_flag = True

                    if rcv_date:
                        print('Updating Order_Rcv_Date')
                        update_1 = """UPDATE Sample_Inquiry_Mt SET Order_Rcv_Date = %s WHERE INQ_Code = %s"""
                        cursor.execute(update_1, (rcv_date, inq_code))
                        save_flag = True

                    if ex_factory:
                        print('Updating Ex_Factory_Date')
                        update_2 = """UPDATE Sample_Inquiry_Mt SET Ex_Factory_Date = %s WHERE INQ_Code = %s"""
                        cursor.execute(update_2, (ex_factory, inq_code))
                        save_flag = True

                        # Insert new entry into Sample_Inquiry_ExFactory if different
                        ex_factory_date = datetime.strptime(ex_factory, "%Y-%m-%d").date()

                        sql_exfactory = """SELECT TOP 1 Ex_Factory_Date FROM Sample_Inquiry_ExFactory 
                                        WHERE INQ_Code = %s ORDER BY ID DESC"""
                        cursor.execute(sql_exfactory, (inq_code,))
                        is_exists = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

                        if not is_exists or is_exists[0]['Ex_Factory_Date'] != ex_factory_date:
                            insert_exfactory = """
                                INSERT INTO Sample_Inquiry_ExFactory (INQ_Code, Ex_Factory_Date, Entry_On, Entry_by)
                                VALUES (%s, %s, %s, %s)
                            """
                            cursor.execute(insert_exfactory, (inq_code, ex_factory, entry_on, entry_by))
                            save_flag = True
                            print('Inserted new Ex_Factory_Date')

            if save_flag:
                messages.success(request, 'Order No Has Been Updated Successfully')
            elif error_flag:
                messages.warning(request, 'Unable to Update the Order No')

        query_string = request.GET.urlencode()
        return redirect(f'/merchant/sample-inquiry-report/?{query_string}')

    
    
    # def post(self,request):
        
    #     count = int(request.POST.get('count'))
    #     save_flag = False
    #     error_flag = False
        
    #     entry_on = datetime.now()
    #     entry_by = request.session.get('userid')
        
    #     with connection.cursor() as cursor:
            
    #         for i in range(count):
                
    #             order_no = request.POST.getlist(f'order_no_{i+1}')
    #             inq_code = request.POST.get(f'inq_code_{i+1}')
    #             rcv_date = request.POST.get(f'rcv_date_{i+1}') or None
    #             ex_factory = request.POST.get(f'ex_factory_{i+1}') or None
                
    #             print('ex_factory', ex_factory)
                
    #             order_no = ','.join(order_no)
                
    #             if order_no or rcv_date or ex_factory:
    #                     print('calkdgjal;dkjg;ladkj')
                        
    #                     if order_no:
    #                         print('order_no')
    #                         update = """ update Sample_Inquiry_Mt set Order_No = %s
    #                                             where INQ_Code = %s """
    #                         cursor.execute(update,(order_no, inq_code))
                            
    #                         update_fit = """ update Tna_Mt set Order_No = %s where INQ_Code = %s """
    #                         cursor.execute(update_fit, (order_no, inq_code))
                            
    #                         save_flag = True
                            
    #                     if rcv_date:
    #                         print('rcv_date')
    #                         update_1 = """ update Sample_Inquiry_Mt set Order_Rcv_Date = %s
    #                                             where INQ_Code = %s """
    #                         cursor.execute(update_1,(rcv_date, inq_code))
    #                         save_flag = True    
                            
    #                     if ex_factory:
    #                         print('ex_factory')
    #                         update_2 = """ update Sample_Inquiry_Mt set Ex_Factory_Date = %s 
    #                                             where INQ_Code = %s """
    #                         cursor.execute(update_2,(ex_factory, inq_code))
    #                         save_flag = True

    #                     if ex_factory:

                            
    #                         ex_factory_date = datetime.strptime(ex_factory, "%Y-%m-%d").date()
                            
    #                         print("type(ex_factory_date)", type(ex_factory_date))
                            
    #                         sql_exfactory = """ select top 1 Ex_Factory_Date from Sample_Inquiry_ExFactory where INQ_Code = %s order by Id desc """
    #                         cursor.execute(sql_exfactory, (inq_code, ))
    #                         is_exists = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                            
    #                         print('not is_exists', not is_exists)

    #                         # if is_exists['Ex_Factory_Date'][0] != ex_factory or len(is_exists) == 0:
    #                         # if not is_exists or is_exists[0]['Ex_Factory_Date'] != ex_factory:
    #                         # if not is_exists or is_exists[0]['Ex_Factory_Date'].date() != ex_factory_date:
    #                         if not is_exists or is_exists[0]['Ex_Factory_Date'] != ex_factory_date:

    #                             insert_exfactory = """ insert into Sample_Inquiry_ExFactory (INQ_Code, Ex_Factory_Date, Entry_On, Entry_by) values(%s, %s, %s, %s) """
    #                             cursor.execute(insert_exfactory, (inq_code, ex_factory, entry_on, entry_by))
    #                             save_flag = True
    #                             print('called ----------')
                        
    #         if save_flag:
    #             messages.success(request,'Order No Has Been Updated Successfully')
                
    #         elif error_flag:
    #             messages.warning(request,'Unable to Update the Order No')
                
        
    #     query_string = request.GET.urlencode()
    #     return redirect(f'/merchant/sample-inquiry-report/?{query_string}')