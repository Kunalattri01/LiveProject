from django.views import View
from django.shortcuts import render, redirect
from Database.models import *
from django.db.models import F
from django.db import connection, connections
from django.http import JsonResponse
from datetime import datetime
from django.contrib import messages
from decimal import Decimal

class SampleInquiryView(View):
    
    def get(self,request):

        dropdown_buyers = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values(apps_buyer_code = F("buyer_code__app_buyer_code"),buyer_name =F("buyer_code__buyer_name")).order_by('buyer_name')
        order_grp = OrderGroup.objects.filter(active=True).values('order_group_code','order_group_name').order_by('order_group_name')
        merchant_data = Employee.objects.filter(active=True,emp_desg__desg_name='MERCHANT').values('empcode','empname').order_by('empname')
        shell_fab_qlty = FabricQuality.objects.filter(active = True,is_lining=False).values('quality_name').order_by('quality_name')
        lining_fab_qlty = FabricQuality.objects.filter(active = True,is_lining=True).values('quality_name').order_by('quality_name')
        seasons = Season_Mt.objects.filter(active=True).values('code_id','season_name').order_by('season_name')
        product_categories = Product_Mt.objects.filter(active = True).values('code_id','product_name').order_by('product_name')
        sustainable_fabric_data = SustainableFabric.objects.filter(active = True).values('su_fabric_name','su_fabric_code').order_by("su_fabric_name")
        
        with connections['APPSDATA'].cursor() as cursor:
            
            sql_apps = """ select VENDOR_CODE, VENDOR_NAME from APVENDOR_MT order by VENDOR_NAME """
            cursor.execute(sql_apps)
            dropdown_vendors =  [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
        
        if call:= request.GET.get('call'):
            
            if call == 'get_style':
                selectedBuyer = request.GET.get('buyer')
                inq_code = request.GET.get('inq_code')
                is_repeat = 1 if request.GET.get('is_repeat') == '1' else None

                print('selectedBuyer:', selectedBuyer)
                print('inq_code:', inq_code)
                print('is_repeat:', is_repeat)

                if not selectedBuyer:
                    return JsonResponse([], safe=False)

                with connection.cursor() as cursor:
                    base_query = """
                        SELECT Dt.style_no 
                        FROM Design_Dt Dt
                        JOIN Buyer_Mt B ON Dt.Buyer_Code = B.Buyer_Code
                        WHERE Dt.Is_Selected = 1 AND Dt.Is_Deleted = 0 
                        AND B.App_Buyer_Code = %s
                    """
                    
                    if not is_repeat and not inq_code:
                        
                        # base_query =  """ Select Repeat_Style_No, style_no from Sample_Inquiry_Mt where Is_Repeat = 1 and Buyer_Code = %s  """
                        base_query += """ AND Dt.Dev_Code not IN (SELECT Dev_Code FROM Sample_Inquiry_Mt) """
                        
                        params = [selectedBuyer]

                        Status = 'Fresh Entry'
                        print(Status)
                        
                    elif is_repeat and inq_code:
                        base_query = """ Select style_no from Sample_Inquiry_Mt where Inq_Code = %s """
                        
                        params = [inq_code]

                        Status = 'Update Repeat Entry'
                        
                    elif is_repeat: 
                        
                        base_query += """
                            AND Dt.Dev_Code IN (
                                SELECT Dev_Code FROM Sample_Inquiry_Mt WHERE Closed_Status = 1
                            )
                        """
                        params = [selectedBuyer]
                        Status = 'Repeat Entry/Update'
                        
                        print(Status)
                        
                    elif not is_repeat and inq_code:
                  
                        base_query += """ AND Dt.Dev_Code  IN (SELECT Dev_Code FROM Sample_Inquiry_Mt where closed_status = 0 ) """

                        params = [selectedBuyer]
                        Status = 'Fresh Update'
                        print(Status)

                    # if is_repeat and inq_code:
                    #     print('jfakjfka')
                    #     base_query =  """ Select Repeat_Style_No, style_no from Sample_Inquiry_Mt where Is_Repeat = 1 and Buyer_Code = %s  """
                    #     params = [selectedBuyer]
                        
                    #     Status = 'Repeat Updation'
                        
                    # elif is_repeat: 
                    #     print('elif 1')
                    #     base_query += """
                    #         AND Dt.Dev_Code IN (
                    #             SELECT Dev_Code FROM Sample_Inquiry_Mt WHERE Closed_Status = %s
                    #         )
                    #     """
                    #     params = [selectedBuyer, is_repeat]
                        
                    #     Status = 'Repeat Entry'
                        
                    # elif not is_repeat:
                    #     print('elif 2')
                    #     base_query += """
                    #         AND Dt.Dev_Code NOT IN (
                    #             SELECT Dev_Code FROM Sample_Inquiry_Mt WHERE Closed_Status = 1
                    #         )
                    #     """
                    #     params = [selectedBuyer]
                        
                    #     Status = 'Fresh Entry'


                    cursor.execute(base_query, params)
                    dropdown_styles = [
                        {cursor.description[i][0]: value for i, value in enumerate(row)}
                        for row in cursor.fetchall()
                    ]
                    
                    # dropdown_styles = list(Design.objects.filter(is_selected = True, is_deleted = False, buyer_code__app_buyer_code = selectedBuyer).values('style_no'))
                    Status = 'Repeat Updation'
                    context = {
                        'dropdown_styles' : dropdown_styles,
                        'Status': Status,
                    }

                return JsonResponse(context, safe=False)
                
            elif call == 'get_data':
                INQ_Code = request.GET.get('inq_code')
                
                with connection.cursor() as cursor:
                    fetch_data = """ SELECT mt.*, dt.Quotation_Count, dt.Buyer_Price, dt.Buyer_Price_Date, dt.Cost_Price, dt.ISHMAN_Price, dt.Closed_Price, dt.Closed_Date, 
                                        dt.Closed_Status, dt.Remarks
                                        FROM Sample_Inquiry_Mt mt
                                        LEFT JOIN Sample_Inquiry_Dt dt 
                                            ON mt.INQ_Code = dt.INQ_Code
                                            AND dt.Entry_On = (
                                                SELECT MAX(Entry_On) 
                                                FROM Sample_Inquiry_Dt 
                                                WHERE INQ_Code = mt.INQ_Code
                                            )
                                        WHERE mt.INQ_Code = %s """
                    cursor.execute(fetch_data,(INQ_Code,))
                    saved_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    # -------------- shell fab dtls other than Shell and lining ------------------------
                    
                    # fetch_fab_dtls = """ select * from Sample_Inquiry_Fabric_Dt WHERE Lining_Shell NOT IN ('S', 'L') AND INQ_Code = %s """
                    # cursor.execute(fetch_fab_dtls,(INQ_Code,))
                    # fab_dtls = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    fetch_fab_dtls = """ WITH RankedEntries AS (
                                SELECT 
                                    *,
                                    ROW_NUMBER() OVER (PARTITION BY Lining_Shell ORDER BY Entry_On DESC) AS rn
                                FROM Sample_Inquiry_Fabric_Dt
                                WHERE INQ_CODE = %s
                                AND Lining_Shell IN ('S1','S2','S3','S4')
                            )
                            SELECT *
                            FROM RankedEntries
                            WHERE rn = 1; """
                                    
                    cursor.execute(fetch_fab_dtls,(INQ_Code,))
                    fab_dtls = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                    
                    # -------------- saved quotation to show the them in the table in the entry form ------------------------
                    fetch_quotation = """ select * from Sample_Inquiry_Dt where INQ_Code = %s Order by Quotation_Count """
                    cursor.execute(fetch_quotation,(INQ_Code,))
                    saved_quotation = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    cursor.close()
                                        
                    context = {
                        'saved_data': saved_data,
                        'saved_quotation': saved_quotation,
                        'fab_dtls': fab_dtls,
                    }

                    return JsonResponse(context,safe=False)
                
            elif call == 'get_input':
                SelectedStyle = request.GET.get('style_no')
                
                print('SelectedStyle : ', SelectedStyle)
                
                if SelectedStyle:
                    
                    with connection.cursor() as cursor:
                        sql_input = """ Select D.*, S.Season_Code, S.Category_Code, S.Shell_Sustainable_Fabric, S.Shell_Avg, S.Shell_Width,
                                            S.Greige_Shell_Price, S.Shell_Price as Final_Shell_Price, S.Shell_Vendor, 
                                            S.Lining_Sustainable_Fabric, S.Lining_Avg, S.Lining_Width, S.Greige_Lining_Price, 
                                            S.Lining_Price as Final_Lining_Price, S.Lining_Vendor
                                            from Design_Dt D 
                                            left join Sample_Inquiry_Mt S on D.Dev_Code = S.Dev_Code
                                            where D.Is_Selected = 1 and D.Is_Deleted = 0 and D.Style_No = %s """
                                            
                        cursor.execute(sql_input, (SelectedStyle, ))
                        input_dtls = [{cursor.description[i][0] :  value  for i,value in enumerate(row)} for row in cursor.fetchall()]  # Fetch results
                    
                    # input_dtls = list(Design.objects.filter(is_selected = True, is_deleted = False, style_no = SelectedStyle).values())
                    
                    with connections['PAYROLL'].cursor() as cursor:
                        
                        sql = f"""Select * From employee Where des_code IN(26,121,128,131,29,2,110)""" # mention the designation code of designers don't forget to do this
                        cursor.execute(sql)
                        employee_data = [{cursor.description[i][0] :  value  for i,value in enumerate(row)} for row in cursor.fetchall()]  # Fetch results
                        
                        cursor.close()

                    for row in input_dtls:
                        design_code = str(row['Designers']).split(',')
                        designer_names = ''
                        for item in design_code:
                            for val in employee_data:
                                if int(item) == int(val['pay_code']):
                                    designer_names += val['name'] + ', '  # Adding a comma and space after each name
                        designer_names = designer_names.rstrip(', ')  # Remove the last comma and space
                        row['designer_names'] = designer_names
                    
                    return JsonResponse(input_dtls,safe=False)
                
            elif call == 'get_image':
                
                if dev_code:= request.GET.get('dev_code'):
                
                    image_data = list(Design.objects.filter(dev_code = dev_code).values('final_garment_pic'))
                    return JsonResponse(image_data, safe=False)
        
        context = {
            'dropdown_buyers': dropdown_buyers,
            'dropdown_vendors': dropdown_vendors,
            "show_input_block": True,
            "order_grp": order_grp,
            "seasons": seasons,
            'merchant_data': merchant_data,
            'shell_fab_qlty': shell_fab_qlty,
            'lining_fab_qlty': lining_fab_qlty,
            "base_rights" : request.base_rights,
            'product_categories': product_categories,
            'sustainable_fabric_data': sustainable_fabric_data,
        }
        
        return render(request,'sample_inquiry.html',context)
    
    def post(self,request):
        
        current_date = datetime.now().strftime("%d%m%y")
        
        is_repeat = 1 if request.POST.get('is_repeat') == '1' else 0

        INQ_Code = request.POST.get('inq_code')
        buyer_code = request.POST.get('buyer_code')
        # style_no = request.POST.get('style_no')
        style_no = request.POST.get('style_no', '').strip()
        order_no = request.POST.get('order_no')
        designer_name = request.POST.get('designer_name')
        
        merchant_code = request.POST.get('merchant_name')
        order_grp = request.POST.get('order_grp')
        dev_code = request.POST.get('dev_code')
        
        shell_qlty = request.POST.get('shell_qlty')
        # shell_qlty = request.POST.getlist('shell_qlty')
        shell_sustainable = request.POST.getlist('shell_sustainable')
        shell_avg = request.POST.get('shell_avg') or None
        shell_width = request.POST.get('shell_width') or None
        shell_greige_price = request.POST.get('shell_greige_price') or None
        shell_price = request.POST.get('shell_price') or None
        shell_vendor = request.POST.get('shell_vendor')
        
        lining_qlty = request.POST.get('lining_qlty')
        # lining_qlty = request.POST.getlist('lining_qlty')
        lining_sustainable = request.POST.getlist('lining_sustainable')
        lining_avg = request.POST.get('lining_avg') or None
        lining_width = request.POST.get('lining_width') or None
        lining_greige_price = request.POST.get('lining_greige_price') or None
        lining_price = request.POST.get('lining_price') or None
        lining_vendor = request.POST.get('lining_vendor')
        
        # shell_qlty = request.POST.get('shell_qlty')
        shell_qlty_1 = request.POST.get('shell_qlty_1')
        shell_sustainable_1 = request.POST.getlist('shell_sustainable_1')
        shell_avg_1 = request.POST.get('shell_avg_1') or None
        shell_width_1 = request.POST.get('shell_width_1') or None
        shell_greige_price_1 = request.POST.get('shell_greige_price_1') or None
        shell_price_1 = request.POST.get('shell_price_1') or None
        shell_vendor_1 = request.POST.get('shell_vendor_1')
        
        shell_qlty_2 = request.POST.get('shell_qlty_2')
        shell_sustainable_2 = request.POST.getlist('shell_sustainable_2')
        shell_avg_2 = request.POST.get('shell_avg_2') or None
        shell_width_2 = request.POST.get('shell_width_2') or None
        shell_greige_price_2 = request.POST.get('shell_greige_price_2') or None
        shell_price_2 = request.POST.get('shell_price_2') or None
        shell_vendor_2 = request.POST.get('shell_vendor_2')
            
        shell_qlty_3 = request.POST.get('shell_qlty_3')
        shell_sustainable_3 = request.POST.getlist('shell_sustainable_3')
        shell_avg_3 = request.POST.get('shell_avg_3') or None
        shell_width_3 = request.POST.get('shell_width_3') or None
        shell_greige_price_3 = request.POST.get('shell_greige_price_3') or None
        shell_price_3 = request.POST.get('shell_price_3') or None
        shell_vendor_3 = request.POST.get('shell_vendor_3')
        
        shell_qlty_4 = request.POST.get('shell_qlty_4')
        shell_sustainable_4 = request.POST.getlist('shell_sustainable_4')
        shell_avg_4 = request.POST.get('shell_avg_4') or None
        shell_width_4 = request.POST.get('shell_width_4') or None
        shell_greige_price_4 = request.POST.get('shell_greige_price_4') or None
        shell_price_4 = request.POST.get('shell_price_4') or None
        shell_vendor_4 = request.POST.get('shell_vendor_4')

        quotation_count = request.POST.get('quotation_count')
        buyer_quoted = request.POST.get('buyer_quoted') or None
        buyer_quoted_date = request.POST.get('buyer_quoted_date') or None
        cost_price = request.POST.get('cost_price') or None
        ishman_quoted = request.POST.get('ishman_quoted') or None 
        closed_quoted = request.POST.get('closed_quoted') or None
        remarks = request.POST.get('remarks')
        closed_date = request.POST.get('closed_date') or None
        closed_status = request.POST.get('closed_status') 
        
        closed_on = datetime.now() if closed_status == "1" else None
        
        entry_by = request.session.get('userid')
        entry_on = datetime.now()
        
        print()
        
        if is_repeat == 1:
            with connection.cursor() as cursor:
                sql = """ SELECT COUNT(*) AS Style_Count FROM Sample_Inquiry_Mt WHERE Style_No LIKE %s """
                cursor.execute(sql, (style_no + '%', ))
                repeat_count = cursor.fetchone()[0]
                
                repeat_style = style_no
                style_no = f'{style_no} R-{repeat_count}'
                
        else:
            repeat_style = ''

            print('style_no' , style_no)
            print('repeat_style' , repeat_style)
        
        # lining_qlty = ','.join(lining_qlty)
        # shell_qlty = ','.join(shell_qlty)
        
        lining_sustainable = ','.join(lining_sustainable)

        shell_sustainable = ','.join(shell_sustainable)
        shell_sustainable_1 = ','.join(shell_sustainable_1)
        shell_sustainable_2 = ','.join(shell_sustainable_2)
        shell_sustainable_3 = ','.join(shell_sustainable_3)
        shell_sustainable_4 = ','.join(shell_sustainable_4)
        
        
        Order_Qty = request.POST.get('order_qty')
        season_code = request.POST.get('season_code') or None
        
        product_category = request.POST.get('product_category')
        order_rcv_date = request.POST.get('order_rcv_date') or None
        ex_factory = request.POST.get('ex_factory') or None
        
        saved_flag = False
        
        with connection.cursor() as cursor:

            if not INQ_Code:

                fetch = """ SELECT ISNULL(MAX(CAST(SUBSTRING(INQ_Code, LEN(INQ_Code) - CHARINDEX('/', REVERSE(INQ_Code)) + 2, 
                                LEN(INQ_Code)) AS INT)), 0) + 1 AS Max_Value FROM Sample_Inquiry_Mt """
                                
                cursor.execute(fetch)
                id_tuple = cursor.fetchone()
                id_value = id_tuple[0]
                
                INQ_Code = f"SI/{current_date}/{id_value}"
                
                insert_mt = """ insert into Sample_Inquiry_Mt(INQ_Code, Buyer_Code, Style_No, Order_No, Designers, Merchant_Code, Order_Group, Dev_Code, 
                                    Shell_Fab_Qlty, Shell_Avg, Shell_Width, Shell_Price, Shell_Vendor, Lining_Fab_Qlty, Lining_Avg, Lining_Width, 
                                    Lining_Price, Lining_Vendor, Order_Qty, Entry_by, Entry_On, Greige_Shell_Price, Greige_Lining_Price, Season_Code, 
                                    Order_Rcv_Date, Category_Code, Ex_Factory_Date, Shell_Sustainable_Fabric, Lining_Sustainable_Fabric, Closed_Status, Closed_Datetime, Is_Repeat, Repeat_Style_No) 
                                    values(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) """
                                    
                cursor.execute(insert_mt,(INQ_Code, buyer_code, style_no, order_no, designer_name, merchant_code, order_grp, dev_code, shell_qlty, shell_avg, 
                                        shell_width, shell_price, shell_vendor, lining_qlty, lining_avg, lining_width, lining_price, lining_vendor,
                                        Order_Qty, entry_by, entry_on, shell_greige_price, lining_greige_price, season_code, order_rcv_date, product_category, ex_factory, shell_sustainable, lining_sustainable, closed_status, closed_on, is_repeat, repeat_style))
                
                if ex_factory:
                    insert_exfactory = """
                        INSERT INTO Sample_Inquiry_ExFactory (INQ_Code, Ex_Factory_Date, Entry_On, Entry_by)
                        VALUES (%s, %s, %s, %s)
                    """
                    cursor.execute(insert_exfactory, (INQ_Code, ex_factory, entry_on, entry_by))
                
                saved_flag = True
                
                insert_fab_dtls = """ insert into Sample_Inquiry_Fabric_Dt(INQ_Code, Fabric_Qlty, Fabric_Avg, Fabric_Width, Greige_Fabric_Price, Fabric_Price, Vendor_Code, 
                                            Lining_Shell, Entry_by, Entry_On, Sustainable_Type)
                                            values(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"""
                      
                if shell_qlty and shell_avg:           
                    cursor.execute(insert_fab_dtls,(INQ_Code, shell_qlty, shell_avg, shell_width, shell_greige_price, shell_price, shell_vendor,'S', entry_by, entry_on, shell_sustainable))
                    saved_flag = True
                    
                if shell_qlty_1 and shell_avg_1:           
                    cursor.execute(insert_fab_dtls,(INQ_Code, shell_qlty_1, shell_avg_1, shell_width_1, shell_greige_price_1, shell_price_1, shell_vendor_1,'S1', entry_by, entry_on, shell_sustainable_1))
                    saved_flag = True
                    
                if shell_qlty_2 and shell_avg_2:           
                    cursor.execute(insert_fab_dtls,(INQ_Code, shell_qlty_2, shell_avg_2, shell_width_2, shell_greige_price_2, shell_price_2, shell_vendor_2,'S2', entry_by, entry_on, shell_sustainable_2))
                    saved_flag = True
                    
                if shell_qlty_3 and shell_avg_3:           
                    cursor.execute(insert_fab_dtls,(INQ_Code, shell_qlty_3, shell_avg_3, shell_width_3, shell_greige_price_3, shell_price_3, shell_vendor_3,'S3', entry_by, entry_on, shell_sustainable_3))
                    saved_flag = True
                    
                if shell_qlty_4 and shell_avg_4:           
                    cursor.execute(insert_fab_dtls,(INQ_Code, shell_qlty_4, shell_avg_4, shell_width_4, shell_greige_price_4, shell_price_4, shell_vendor_4,'S4', entry_by, entry_on, shell_sustainable_4))
                    saved_flag = True
                    
                if lining_qlty and lining_avg:
                    cursor.execute(insert_fab_dtls,(INQ_Code, lining_qlty, lining_avg, lining_width, lining_greige_price, lining_price, lining_vendor,'L', entry_by, entry_on, lining_sustainable))
                    saved_flag = True
                    
                    
                if quotation_count:
                    
                    insert_dt = """ insert into Sample_Inquiry_Dt(INQ_Code, Quotation_Count, Buyer_Price, Buyer_Price_Date, Cost_Price, ISHMAN_Price, Closed_Price, Remarks, 
                                        Closed_Date, Closed_Status, Entry_by, Entry_On) 
                                        values(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) """         
                    cursor.execute(insert_dt,(INQ_Code, quotation_count, buyer_quoted, buyer_quoted_date, cost_price, ishman_quoted, closed_quoted, remarks, 
                                                closed_date, closed_status, entry_by, entry_on))
                    saved_flag = True
                
            else:
                                                                                                
                # check = """ select top 1 Shell_Fab_Qlty, Shell_Sustainable_Fabric, Shell_Avg, Shell_Width, Greige_Shell_Price, Shell_Price, Shell_Vendor, Lining_Fab_Qlty, 
                #                 Lining_Sustainable_Fabric, Lining_Avg, Lining_Width, Greige_Lining_Price, Lining_Price, Lining_Vendor, Entry_by, Entry_On 
                #                 from 
                #                     Sample_Inquiry_Mt
                #                 where 
                #                     INQ_Code = %s order by INQ_Code desc """
                
                check = """ WITH RankedEntries AS (
                                SELECT 
                                    *,
                                    ROW_NUMBER() OVER (PARTITION BY Lining_Shell ORDER BY Entry_On DESC) AS rn
                                FROM Sample_Inquiry_Fabric_Dt
                                WHERE INQ_CODE = %s
                                AND Lining_Shell IN ('S', 'S1','S2','S3','S4', 'L')
                            )
                            SELECT *
                            FROM RankedEntries
                            WHERE rn = 1; """
                                    
                cursor.execute(check,(INQ_Code,))
                fabric_dtls = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                print('fabric_dtls : ', fabric_dtls)
                
                lining = [row for row in fabric_dtls if row['Lining_Shell'] == 'L']
                
                if lining:
                    lining = lining[0]

                shell = [row for row in fabric_dtls if row['Lining_Shell'] == 'S']
                if shell:
                    shell = shell[0]

                shell_1 = [row for row in fabric_dtls if row['Lining_Shell'] == 'S1']
                if shell_1:
                    shell_1 = shell_1[0]

                shell_2 = [row for row in fabric_dtls if row['Lining_Shell'] == 'S2']
                if shell_2:
                    shell_2 = shell_2[0]

                shell_3 = [row for row in fabric_dtls if row['Lining_Shell'] == 'S3']
                if shell_3:
                    shell_3 = shell_3[0]

                shell_4 = [row for row in fabric_dtls if row['Lining_Shell'] == 'S4']
                if shell_4:
                    shell_4 = shell_4[0]
                    
                
                print('lining_qlty : ', lining_qlty)
                print('lining-------- : ', lining)
                
                if lining_qlty:
                    if (
                        
                        lining['Fabric_Qlty'] != lining_qlty or 
                        lining['Sustainable_Type'] != lining_sustainable or 
                        
                        (lining['Fabric_Avg'] is None and lining_avg) or (lining['Fabric_Avg'] != Decimal(lining_avg) if lining_avg else lining_avg) or
                        (lining['Fabric_Width'] is None and lining_width) or (lining['Fabric_Width'] != Decimal(lining_width) if lining_width else lining_width) or
                        
                        (lining['Greige_Fabric_Price'] is None and lining_greige_price) or (lining['Greige_Fabric_Price'] != Decimal(lining_greige_price) if lining_greige_price else lining_greige_price) or 
                        (lining['Fabric_Price'] is None and lining_price) or (lining['Fabric_Price'] != Decimal(lining_price) if lining_price else lining_price) or 
                        lining['Vendor_Code'] != lining_vendor 
                        or lining['Lining_Shell'] != 'L'
                    ):
                        
                        if lining_qlty:
                        
                            insert_lining = """ insert into Sample_Inquiry_Fabric_Dt(INQ_Code, Fabric_Qlty, Sustainable_Type, Fabric_Avg, Fabric_Width, Greige_Fabric_Price, Fabric_Price, 
                                                    Vendor_Code, Lining_Shell, Entry_by, Entry_On) 
                                                    values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
                                            
                            cursor.execute(insert_lining,(INQ_Code, lining_qlty, lining_sustainable, lining_avg, lining_width, lining_greige_price, lining_price, lining_vendor,'L', 
                                                        entry_by, entry_on))
                        
                            update_mt =  """ update Sample_Inquiry_Mt set Lining_Fab_Qlty = %s, Lining_Avg = %s, Lining_Width = %s, Greige_Lining_Price = %s, Lining_Price = %s, 
                                                Lining_Sustainable_Fabric = %s, Lining_Vendor = %s, Updated_by = %s, Updated_On = %s where INQ_Code = %s """    
                                        
                            cursor.execute(update_mt,(lining_qlty, lining_avg, lining_width, lining_greige_price, lining_price, lining_sustainable, lining_vendor, entry_by, entry_on, INQ_Code))
                            saved_flag = True
                
                if shell_qlty:
                    if ((not shell) or 
                        
                        shell['Fabric_Qlty'] != shell_qlty or 
                        shell['Sustainable_Type'] != shell_sustainable or 
                        
                        (shell['Fabric_Avg'] is None and shell_avg) or (shell['Fabric_Avg'] != Decimal(shell_avg) if shell_avg else shell_avg) or
                        (shell['Fabric_Width'] is None and shell_width) or (shell['Fabric_Width'] != Decimal(shell_width) if shell_width else shell_width) or
                        
                        (shell['Greige_Fabric_Price'] is None and shell_greige_price) or (shell['Greige_Fabric_Price'] != Decimal(shell_greige_price) if shell_greige_price else shell_greige_price) or 
                        (shell['Fabric_Price'] is None and shell_price) or (shell['Fabric_Price'] != Decimal(shell_price) if shell_price else shell_price) or 
                        shell['Vendor_Code'] != shell_vendor 
                        or shell['Lining_Shell'] != 'S'
                    ):
                        
                        if shell_qlty:
                                
                            insert_shell = """ insert into Sample_Inquiry_Fabric_Dt(INQ_Code, Fabric_Qlty, Sustainable_Type, Fabric_Avg, Fabric_Width, Greige_Fabric_Price, Fabric_Price, 
                                                    Vendor_Code, Lining_Shell, Entry_by, Entry_On)  values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
                                            
                            cursor.execute(insert_shell,(INQ_Code, shell_qlty, shell_sustainable, shell_avg, shell_width, shell_greige_price, shell_price, shell_vendor,'S', entry_by, 
                                                            entry_on))
                            
                            
                            update_mt =  """ update Sample_Inquiry_Mt set Shell_Fab_Qlty = %s, Shell_Avg = %s, Shell_Width = %s, Greige_Shell_Price = %s, Shell_Price = %s, 
                                                    Shell_Sustainable_Fabric = %s, Shell_Vendor = %s, Updated_by = %s, Updated_On = %s where INQ_Code = %s """    
                                            
                            cursor.execute(update_mt,(shell_qlty, shell_avg, shell_width,shell_greige_price, shell_price, shell_sustainable, shell_vendor, entry_by, entry_on, INQ_Code))
                            saved_flag = True
                if shell_qlty_1:
                    if ((not shell_1) or 
                        
                        shell_1['Fabric_Qlty'] != shell_qlty_1 or 
                        shell_1['Sustainable_Type'] != shell_sustainable_1 or 
                        
                        (shell_1['Fabric_Avg'] is None and shell_avg_1) or (shell_1['Fabric_Avg'] != Decimal(shell_avg_1) if shell_avg_1 else shell_avg_1) or
                        (shell_1['Fabric_Width'] is None and shell_width_1) or (shell_1['Fabric_Width'] != Decimal(shell_width_1) if shell_width_1 else shell_width_1) or
                        
                        (shell_1['Greige_Fabric_Price'] is None and shell_greige_price_1) or (shell_1['Greige_Fabric_Price'] != Decimal(shell_greige_price_1) if shell_greige_price_1 else shell_greige_price_1) or 
                        (shell_1['Fabric_Price'] is None and shell_price_1) or (shell_1['Fabric_Price'] != Decimal(shell_price_1) if shell_price_1 else shell_price_1) or 
                        shell_1['Vendor_Code'] != shell_vendor_1 
                        or shell_1['Lining_Shell'] != 'S1'
                    ):
                        
                        if shell_qlty_1:
                                
                            insert_shell_1 = """ insert into Sample_Inquiry_Fabric_Dt(INQ_Code, Fabric_Qlty, Sustainable_Type, Fabric_Avg, Fabric_Width, Greige_Fabric_Price, Fabric_Price, 
                                                    Vendor_Code, Lining_Shell, Entry_by, Entry_On)  values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
                                            
                            cursor.execute(insert_shell_1,(INQ_Code, shell_qlty_1, shell_sustainable_1, shell_avg_1, shell_width_1, shell_greige_price_1, shell_price_1, 
                                                       shell_vendor_1,'S1', entry_by, entry_on))
                            saved_flag = True
                if shell_qlty_2:

                    if ((not shell_2) or 
                        
                        shell_2['Fabric_Qlty'] != shell_qlty_2 or 
                        shell_2['Sustainable_Type'] != shell_sustainable_2 or 
                        
                        (shell_2['Fabric_Avg'] is None and shell_avg_2) or (shell_2['Fabric_Avg'] != Decimal(shell_avg_2) if shell_avg_2 else shell_avg_2) or
                        (shell_2['Fabric_Width'] is None and shell_width_2) or (shell_2['Fabric_Width'] != Decimal(shell_width_2) if shell_width_2 else shell_width_2) or
                        
                        (shell_2['Greige_Fabric_Price'] is None and shell_greige_price_2) or (shell_2['Greige_Fabric_Price'] != Decimal(shell_greige_price_2) if shell_greige_price_2 else shell_greige_price_2) or 
                        (shell_2['Fabric_Price'] is None and shell_price_2) or (shell_2['Fabric_Price'] != Decimal(shell_price_2) if shell_price_2 else shell_price_2) or 
                        shell_2['Vendor_Code'] != shell_vendor_2 
                        or shell_2['Lining_Shell'] != 'S2'
                    ):

                        if shell_qlty_2:
                                
                            insert_shell_2 = """ insert into Sample_Inquiry_Fabric_Dt(INQ_Code, Fabric_Qlty, Sustainable_Type, Fabric_Avg, Fabric_Width, Greige_Fabric_Price, Fabric_Price, 
                                                    Vendor_Code, Lining_Shell, Entry_by, Entry_On)  values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
                                            
                            cursor.execute(insert_shell_2,(INQ_Code, shell_qlty_2, shell_sustainable_2, shell_avg_2, shell_width_2, shell_greige_price_2, shell_price_2, 
                                                        shell_vendor_2,'S2', entry_by, entry_on))
                            saved_flag = True

                if shell_qlty_3:
                    if ((not shell_3) or 
                        
                        shell_3['Fabric_Qlty'] != shell_qlty_3 or 
                        shell_3['Sustainable_Type'] != shell_sustainable_3 or 
                        
                        (shell_3['Fabric_Avg'] is None and shell_avg_3) or (shell_3['Fabric_Avg'] != Decimal(shell_avg_3) if shell_avg_3 else shell_avg_3) or
                        (shell_3['Fabric_Width'] is None and shell_width_3) or (shell_3['Fabric_Width'] != Decimal(shell_width_3) if shell_width_3 else shell_width_3) or
                        
                        (shell_3['Greige_Fabric_Price'] is None and shell_greige_price_3) or (shell_3['Greige_Fabric_Price'] != Decimal(shell_greige_price_3) if shell_greige_price_3 else shell_greige_price_3) or 
                        (shell_3['Fabric_Price'] is None and shell_price_3) or (shell_3['Fabric_Price'] != Decimal(shell_price_3) if shell_price_3 else shell_price_3) or 
                        shell_3['Vendor_Code'] != shell_vendor_3 
                        or shell_3['Lining_Shell'] != 'S3'
                    ):
                        
                        if shell_qlty_3:
                                
                            insert_shell_3 = """ insert into Sample_Inquiry_Fabric_Dt(INQ_Code, Fabric_Qlty, Sustainable_Type, Fabric_Avg, Fabric_Width, Greige_Fabric_Price, Fabric_Price, 
                                                    Vendor_Code, Lining_Shell, Entry_by, Entry_On)  values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
                                            
                            cursor.execute(insert_shell_3,(INQ_Code, shell_qlty_3, shell_sustainable_3, shell_avg_3, shell_width_3, shell_greige_price_3, shell_price_3, 
                                                            shell_vendor_3,'S3', entry_by, entry_on))
                            saved_flag = True
                            
                if shell_qlty_4:
                
                    if ((not shell_4) or 
                        
                        shell_4['Fabric_Qlty'] != shell_qlty_4 or 
                        shell_4['Sustainable_Type'] != shell_sustainable_4 or 
                        
                        (shell_4['Fabric_Avg'] is None and shell_avg_4) or (shell_4['Fabric_Avg'] != Decimal(shell_avg_4) if shell_avg_4 else shell_avg_4) or
                        (shell_4['Fabric_Width'] is None and shell_width_4) or (shell_4['Fabric_Width'] != Decimal(shell_width_4) if shell_width_4 else shell_width_4) or
                        
                        (shell_4['Greige_Fabric_Price'] is None and shell_greige_price_4) or (shell_4['Greige_Fabric_Price'] != Decimal(shell_greige_price_4) if shell_greige_price_4 else shell_greige_price_4) or 
                        (shell_4['Fabric_Price'] is None and shell_price_4) or (shell_4['Fabric_Price'] != Decimal(shell_price_4) if shell_price_4 else shell_price_4) or 
                        shell_4['Vendor_Code'] != shell_vendor_4 
                        or shell_4['Lining_Shell'] != 'S4'
                    ):
                        
                        if shell_qlty_4:
                                
                            insert_shell_4 = """ insert into Sample_Inquiry_Fabric_Dt(INQ_Code, Fabric_Qlty, Sustainable_Type, Fabric_Avg, Fabric_Width, Greige_Fabric_Price, Fabric_Price, 
                                                    Vendor_Code, Lining_Shell, Entry_by, Entry_On)  values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
                                            
                            cursor.execute(insert_shell_4,(INQ_Code, shell_qlty_4, shell_sustainable_4, shell_avg_4, shell_width_4, shell_greige_price_4, shell_price_4, 
                                                            shell_vendor_4,'S4', entry_by, entry_on))
                            saved_flag = True
                        



                # -------------------------- check quotation details -------------------------------------
                check_quotation = """ select top 1 INQ_Code, Quotation_Count, Buyer_Price, Buyer_Price_Date, Cost_Price, ISHMAN_Price, 
                                            Closed_Price, Remarks, Closed_Date, Closed_Status, Entry_by, Entry_On 
                                            from 
                                                Sample_Inquiry_Dt where INQ_Code = %s 
                                            order by 
                                                Entry_On desc """
                                        
                cursor.execute(check_quotation,(INQ_Code,))
                quoted_dtls = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]

                if quoted_dtls:
                    quoted_dtls = quoted_dtls[0]
                
                if ((not quoted_dtls) or 
                    
                        quoted_dtls['Quotation_Count'] != int(quotation_count)
                        or quoted_dtls['Remarks'] != remarks
                        or quoted_dtls['Closed_Status'] != bool(closed_status)
                        
                        or (quoted_dtls['Buyer_Price'] is None and buyer_quoted) or (quoted_dtls['Buyer_Price'] != Decimal(buyer_quoted) if buyer_quoted else buyer_quoted)
                        or (quoted_dtls['ISHMAN_Price'] is None and ishman_quoted) or (quoted_dtls['ISHMAN_Price'] != Decimal(ishman_quoted) if ishman_quoted else ishman_quoted)
                        or (quoted_dtls['Closed_Price'] is None and closed_quoted) or (quoted_dtls['Closed_Price'] != Decimal(closed_quoted) if closed_quoted else closed_quoted)
                        or (quoted_dtls['Cost_Price'] is None and cost_price) or (quoted_dtls['Cost_Price'] != Decimal(cost_price) if cost_price else cost_price)
                        
                        # or (quoted_dtls['Closed_Date'] is None and closed_date) or (quoted_dtls['Closed_Date'] != closed_date)
                        # or (quoted_dtls['Buyer_Price_Date'] is None and buyer_quoted_date) or (quoted_dtls['Buyer_Price_Date'] != buyer_quoted_date)
                    ):
                        if quotation_count:
                        
                            insert_dt = """ insert into Sample_Inquiry_Dt(INQ_Code, Quotation_Count, Buyer_Price, Buyer_Price_Date, 
                                                Cost_Price, ISHMAN_Price, Closed_Price,Remarks, Closed_Date, 
                                                    Closed_Status, Entry_by, Entry_On) values(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) """
                                            
                            cursor.execute(insert_dt,(INQ_Code, quotation_count, buyer_quoted, buyer_quoted_date, cost_price, ishman_quoted,
                                                        closed_quoted, remarks, closed_date, closed_status, entry_by, entry_on))
                            
                            update_mt_1 = """ update Sample_Inquiry_Mt set Closed_Status = %s, Closed_Datetime = %s where INQ_Code = %s """
                            cursor.execute(update_mt_1,(closed_status, closed_on, INQ_Code))
                            saved_flag = True
                    
        if saved_flag:        
            messages.success(request,'Data Has Been Saved Successfully.')
            
        return redirect('SampleInquiryPage')