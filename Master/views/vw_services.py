from django.shortcuts import render , redirect 
from django.views import View
from Database.models import *
# from django.contrib import messages
from django.contrib.messages import get_messages
from django.http import JsonResponse, HttpResponse
from decimal import Decimal
import datetime
from django.db import connections, connection
from UserInterface.utils import Export_Excel

class ServicesView(View):
    def get(self,request):
        
        entry_on = datetime.datetime.now()
        
        from_date = request.GET.get('from_date') or datetime.date(2024, 7, 1)
        to_date = request.GET.get('to_date') or datetime.datetime.now().date()
        
        if call := request.GET.get('call'):
            
            if call == 'save_bom':
        
                with connections['ORACLE'].cursor() as cursor:
                    
                    sql = f""" select Trim(B.BUYER_CODE) as BUYER_CODE, S.STYLE_NO,S.ORDER_NO,S.ORDER_DATE AS BOM_ENTRY_DATE, 
                                    OM.MERCHANDISER, S.SHIPPED_STATUS
                                from order_st_mt S 
                                JOIN ORDER_MT OM ON S.ORDER_NO=OM.ORDER_NO
                                JOIN BUYER_MT B ON S.BUYER_CODE=B.BUYER_CODE
                                where 
                                    S.ORDER_DATE>= '{from_date}' AND S.ORDER_DATE<= '{to_date}' AND  B.BUYER_CODE <> 'DUMMY' 
                                ORDER BY 
                                    TO_NUMBER(REGEXP_SUBSTR(S.ORDER_NO, '[0-9]+$', 1, 1)),S.ORDER_NO """
                        
                    cursor.execute(sql)
                    data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    cursor.close()
                    
                for row in data:
                    result = []
                    result.append({
                        'buyer_code': Buyer_Mt.objects.get(app_buyer_code = row['BUYER_CODE']),
                        'style_no': row['STYLE_NO'],
                        'order_no': row['ORDER_NO'],
                        'bom_entry_date': row['BOM_ENTRY_DATE'],
                        'merchandiser': row['MERCHANDISER'],
                        'shipped_status': row['SHIPPED_STATUS'],
                    })
                    
                    is_data = bomhandover.objects.filter(buyer_code = row['BUYER_CODE'],order_no = row['ORDER_NO'],merchandiser = row['MERCHANDISER'])
                    
                    if is_data.exists():
                        is_data.update(style_no = row['STYLE_NO'],shipped_status = row['SHIPPED_STATUS'])
                        
                    else:
                        bomhandover.objects.create(**result[0])
                        
                # Collect messages for JSON response
                storage = get_messages(request)
                messages_list = [msg.message for msg in storage]

                return JsonResponse({'messages': messages_list})
            
            if call == 'order_st_mt':
                
                with connections['ORACLE'].cursor() as cursor:
                    
                    oracle_sql = f""" SELECT ORDER_NO, STYLE_NO, DELIVERY_DATE,ORDER_DATE, BUYER_CODE, DUE_SEASON, DUE_MONTH,DUE_YEAR, COMPANY_CODE , CATEGORY_CODE,
                                SIZE_GROUP , REMARKS1 ,CURRENCY_CODE, PRICE, SHIPPED_STATUS,SHIPPED_DATE,CANCEL_DATE, 
                                CATEGORY_DESC,BUYER_STYLE, BUYER_ORDER, BUYER_DELIVERY_DATE, ORDER_QTY, SAVE_DATE 
                                FROM ORDER_ST_MT
                                where trunc(SAVE_DATE) >= '{from_date}' AND trunc(SAVE_DATE) <= '{to_date}' """
                                
                    cursor.execute(oracle_sql)
                    data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    cursor.close()
                    
                    for row in data:
                        
                        with connections['APPSDATA'].cursor() as mssql_cursor:
                            
                            check_sql = """  SELECT * FROM order_St_Mt WHERE ORDER_NO = %s  """
                            mssql_cursor.execute(check_sql, [row['ORDER_NO']])
                            saved_record =  [{mssql_cursor.description[i][0]: value for i, value in enumerate(row)} for row in mssql_cursor.fetchall()]

                            if saved_record:
                                
                                update_sql = """ update order_st_mt set STYLE_NO = %s, DELIVERY_DATE = %s, SHIPPED_STATUS = %s, CANCEL_DATE = %s, 
                                                    BUYER_STYLE = %s, BUYER_ORDER = %s, BUYER_DELIVERY_DATE = %s, REMARKS1 = %s WHERE ORDER_NO = %s """
                                                    
                                mssql_cursor.execute(update_sql, (row['STYLE_NO'], row['DELIVERY_DATE'], row['SHIPPED_STATUS'], row['CANCEL_DATE']
                                                     , row['BUYER_STYLE'], row['BUYER_ORDER'], row['BUYER_DELIVERY_DATE'], row['REMARKS1'], row['ORDER_NO']))
                                                            
                            else:

                                insert_sql = """
                                        INSERT INTO order_St_Mt (
                                            ORDER_NO, STYLE_NO, DELIVERY_DATE, ORDER_DATE, BUYER_CODE, DUE_SEASON, DUE_MONTH,
                                            DUE_YEAR, COMPANY_CODE, CATEGORY_CODE, SIZE_GROUP, REMARKS1, CURRENCY_CODE, PRICE,
                                            SHIPPED_STATUS, SHIPPED_DATE, CANCEL_DATE, CATEGORY_DESC, BUYER_STYLE, BUYER_ORDER,
                                            BUYER_DELIVERY_DATE, ORDER_QTY, SAVE_DATE
                                        ) VALUES (
                                            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                                        )
                                    """
                                # Preprocess the row (convert datetime and Decimal if needed)
                                for key, value in row.items():
                                    if isinstance(value, datetime.datetime):
                                        row[key] = value.strftime('%Y-%m-%d')  # Convert datetime to string
                                    elif isinstance(value, Decimal):
                                        row[key] = float(value)  # Convert Decimal to float

                                # Extract values from the row in the same order as the placeholders
                                mssql_cursor.execute(insert_sql, [
                                    row['ORDER_NO'], row['STYLE_NO'], row['DELIVERY_DATE'], row['ORDER_DATE'], row['BUYER_CODE'],
                                    row['DUE_SEASON'], row['DUE_MONTH'], row['DUE_YEAR'], row['COMPANY_CODE'], row['CATEGORY_CODE'],
                                    row['SIZE_GROUP'], row['REMARKS1'], row['CURRENCY_CODE'], row['PRICE'], row['SHIPPED_STATUS'],
                                    row['SHIPPED_DATE'], row['CANCEL_DATE'], row['CATEGORY_DESC'], row['BUYER_STYLE'], row['BUYER_ORDER'],
                                    row['BUYER_DELIVERY_DATE'], row['ORDER_QTY'], row['SAVE_DATE']
                                ])
                                
                            mssql_cursor.close()
                            
            if call == 'order_REQ':
                
                with connections['ORACLE'].cursor() as cursor:
                    oracle_sql = f""" Select S_NO, ORDER_NO, STYLE_NO, ITEM_CODE, ITEM_GROUP, ITEM_SUBGROUP, REQ_QUANTITY, EXCESS_PER, ADJUSTED_QUANTITY, UOM, ITEM_QUANTITY, 
                                            QUANTITY_ORDERED, FABRIC_COLOR, ORD_COMBO_COLOR,COUNTRY_CODE,ITEM_TYPE_CODE,RATE,COLOR_COMBO,SUB_DESCRIPTION,PROCESS_NAME,
                                            ITEM_AVG,QTY_ISSUED, QUANTITY_ALLOCATED, IS_PROCESS from Order_REQ where ITEM_GROUP = 'FABRIC' and ORDER_NO LIKE 'ISH/F-38/%' """
                                            
                    cursor.execute(oracle_sql)
                    data = [{cursor.description[i][0]: values for i,values in enumerate(row)}for row in cursor.fetchall()]   
                    
                    cursor.close()
                    

                    # with connection.cursor() as mssql_cursor:
                    with connections['APPSDATA'].cursor() as mssql_cursor:
                        
                        sql_truncate = "Truncate table Order_REQ"
                        mssql_cursor.execute(sql_truncate)
                        
                        for row in data:
                        # # print('order_no',row['ORDER_NO'])
                        # # check_sql =""" select * from Order_REQ where ORDER_NO = '{row['ORDER_NO']}' """
                        # # mssql_cursor.execute(check_sql,row['ORDER_NO'])
                        # check_sql =f""" select * from Order_REQ where ORDER_NO = '{row['ORDER_NO']}' """
                        # mssql_cursor.execute(check_sql)
                        # saved_record = [{mssql_cursor.description[i][0]: values for i,values in enumerate(row)}for row in mssql_cursor.fetchall()]
                        
                        # if saved_record:
                        #     update_sql = """ update Order_REQ set STYLE_NO = %s, ITEM_CODE = %s, ITEM_GROUP = %s, ITEM_SUBGROUP = %s, REQ_QUANTITY = %s, 
                        #                         ADJUSTED_QUANTITY = %s, FABRIC_COLOR = %s where ORDER_NO = %s """
                        #     mssql_cursor.execute(update_sql,(row['STYLE_NO'], row['ITEM_CODE'], row['ITEM_GROUP'], row['ITEM_SUBGROUP'],
                        #                                 row['REQ_QUANTITY'], row['ADJUSTED_QUANTITY'], row['FABRIC_COLOR'], row['ORDER_NO']))
                        # else:
                            insert_sql = """ insert into Order_REQ (S_NO, ORDER_NO, STYLE_NO, ITEM_CODE, ITEM_GROUP, ITEM_SUBGROUP, REQ_QUANTITY, EXCESS_PER, ADJUSTED_QUANTITY, 
                                                UOM, ITEM_QUANTITY, QUANTITY_ORDERED, FABRIC_COLOR, ORD_COMBO_COLOR,COUNTRY_CODE,ITEM_TYPE_CODE,RATE,COLOR_COMBO,
                                                SUB_DESCRIPTION,PROCESS_NAME,ITEM_AVG,QTY_ISSUED,QUANTITY_ALLOCATED, IS_PROCESS) 
                                                VALUES ( %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s ) """
                                                
                            # Preprocess the row (convert Decimal if needed)
                            for key, value in row.items():
                                if isinstance(value, Decimal):
                                    row[key] = float(value)  # Convert Decimal to float
                            
                            mssql_cursor.execute(insert_sql,[row['S_NO'],row['ORDER_NO'],row['STYLE_NO'],row['ITEM_CODE'],row['ITEM_GROUP'],row['ITEM_SUBGROUP'],row['REQ_QUANTITY'],
                                                row['EXCESS_PER'],row['ADJUSTED_QUANTITY'],row['UOM'],row['ITEM_QUANTITY'],row['QUANTITY_ORDERED'],row['FABRIC_COLOR'],
                                                row['ORD_COMBO_COLOR'], row['COUNTRY_CODE'], row['ITEM_TYPE_CODE'],row['RATE'],row['COLOR_COMBO'],row['SUB_DESCRIPTION'],
                                                row['PROCESS_NAME'],row['ITEM_AVG'],row['QTY_ISSUED'],row['QUANTITY_ALLOCATED'],row['IS_PROCESS']])
                            
                        mssql_cursor.close()
             
            if call == 'Order_Dt':
                
                with connections['ORACLE'].cursor() as cursor:
                    sql_oracle  = f""" select ORDER_NO,STYLE_NO,DELIVERY_DATE,COUNTRY_CODE,COLOR_COMBO,SIZE1,RATIO,USER_RATIO,QUANTITY,EXCESS_PER,
                                            SIZE_GROUP,ADJ_QUANTITY,PRICE,COUNTRYSHIP_STATUS,PO_BO_NO,ARTICLE_NO,SHIP_DATE 
                                            from 
                                                order_dt where order_no in(select order_no from order_st_mt 
                                            where 
                                                order_no like'%ISH/F-38%' AND SAVE_DATE> ='{from_date}' AND SAVE_DATE<='{to_date}')"""
                    
                    cursor.execute(sql_oracle)
                    data =[{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    print('length', len(data))
                    # print('order Dt',data)
                    cursor.close()
                    
                    with connections['APPSDATA'].cursor() as cursor:
                        
                        sql_truncate = "truncate table order_Dt"
                        cursor.execute(sql_truncate)
                        
                        for row in data:
                        
                            insert_sql = """ insert into Order_Dt(ORDER_NO,STYLE_NO,DELIVERY_DATE,COUNTRY_CODE,COLOR_COMBO,SIZE1,RATIO,USER_RATIO,QUANTITY,EXCESS_PER,
                                                SIZE_GROUP,ADJ_QUANTITY,PRICE,COUNTRYSHIP_STATUS,PO_BO_NO,ARTICLE_NO,SHIP_DATE) 
                                                values(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) """
                                                
                            # Preprocess the row (convert Decimal if needed)
                            for key, value in row.items():
                                if isinstance(value, Decimal):
                                    row[key] = float(value)  # Convert Decimal to float
                        
                            cursor.execute(insert_sql,[ row['ORDER_NO'],row['STYLE_NO'],row['DELIVERY_DATE'],row['COUNTRY_CODE'],row['COLOR_COMBO'],
                                                       row['SIZE1'],row['RATIO'],row['USER_RATIO'],row['QUANTITY'],row['EXCESS_PER'],
                                                       row['SIZE_GROUP'],row['ADJ_QUANTITY'],row['PRICE'],row['COUNTRYSHIP_STATUS'],row['PO_BO_NO'],
                                                       row['ARTICLE_NO'],row['SHIP_DATE'] ])   
        
            if call == 'APVendor_Mt':
                with connections['ORACLE'].cursor() as cursor:
                    sql_oracle = f""" select  VENDOR_CODE, VENDOR_NAME, ALTER_VENDOR_NAME, VENDOR_SHORT_NAME, VENDOR_EXTERNAL, VENDOR_TYPE, 
                                        ADDRESS1, ADDRESS2, ADDRESS3, ADDRESS4, CITY_NAME, COUNTRY_CODE, POSTAL_CODE, TEL, FAX, EMAIL, WEB_ADDRESS, 
                                        USER_NAME, U_ID, ACTION, MOD_DATE, PAN_NO, VEN_ACTIVE, VEN_ACCOUNT, SALESTAX_NO, TAXTYPE_ID, CT_PERSON, 
                                        LOCATION, STATE_CODE, VENDOR_FLOOR, IS_BUYER_CODE, MOBILE_NO, VENDOR_GROUP, INHOUSE_VENDOR, GST_REG_NO, VENDOR_REGISTERED
                                        from APVENDOR_MT """
                                        
                    cursor.execute(sql_oracle)
                    data =[{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    print('vendor',data)
                    
                    cursor.close()
                    
                with connections['APPSDATA'].cursor() as cursor:
                        
                    sql_truncate = "truncate table APVENDOR_MT"
                    cursor.execute(sql_truncate)
                    
                    for row in data:
                        
                        insert_sql = """ insert into APVENDOR_MT(VENDOR_CODE, VENDOR_NAME, ALTER_VENDOR_NAME, VENDOR_SHORT_NAME, VENDOR_EXTERNAL, 
                                            VENDOR_TYPE, ADDRESS1, ADDRESS2, ADDRESS3, ADDRESS4, CITY_NAME, COUNTRY_CODE, POSTAL_CODE, TEL, FAX, 
                                            EMAIL, WEB_ADDRESS, USER_NAME, U_ID, ACTION, MOD_DATE, PAN_NO, VEN_ACTIVE, VEN_ACCOUNT, SALESTAX_NO, 
                                            TAXTYPE_ID, CT_PERSON, LOCATION, STATE_CODE, VENDOR_FLOOR, IS_BUYER_CODE, MOBILE_NO, VENDOR_GROUP, 
                                            INHOUSE_VENDOR, GST_REG_NO, VENDOR_REGISTERED) 
                                            values(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
                                                        %s,%s,%s,%s,%s) """
                                            
                        # Preprocess the row (convert Decimal if needed)
                        for key, value in row.items():
                            if isinstance(value, Decimal):
                                row[key] = float(value)  # Convert Decimal to float
                    
                        # Ensure all 34 values are passed
                        cursor.execute(insert_sql, [
                            row['VENDOR_CODE'], row['VENDOR_NAME'], row['ALTER_VENDOR_NAME'], row['VENDOR_SHORT_NAME'], row['VENDOR_EXTERNAL'],
                            row['VENDOR_TYPE'], row['ADDRESS1'], row['ADDRESS2'], row['ADDRESS3'], row['ADDRESS4'],
                            row['CITY_NAME'], row['COUNTRY_CODE'], row['POSTAL_CODE'], row['TEL'], row['FAX'],
                            row['EMAIL'], row['WEB_ADDRESS'], row['USER_NAME'], row['U_ID'], row['ACTION'],
                            row['MOD_DATE'], row['PAN_NO'], row['VEN_ACTIVE'], row['VEN_ACCOUNT'], row['SALESTAX_NO'],
                            row['TAXTYPE_ID'], row['CT_PERSON'], row['LOCATION'], row['STATE_CODE'], row['VENDOR_FLOOR'],
                            row['IS_BUYER_CODE'], row['MOBILE_NO'], row['VENDOR_GROUP'], row['INHOUSE_VENDOR'], row['GST_REG_NO'], row['VENDOR_REGISTERED']
                        ])
        
            if call == 'MERCH_ORDER_COLOR_DT':
                with connections['ORACLE'].cursor() as cursor:
                    sql_oracle = """ select STYLE_NO, ORDER_NO, ITEM_CODE, ORDER_COLOR, PATT_ADJ_QUANTITY from MERCH_ORDER_COLOR_DT 
                                        where ORDER_NO LIKE '%ISH/F-38/%' """
                    
                    cursor.execute(sql_oracle)
                    data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    # print('MERCH_ORDER_COLOR_DT',data)
                    cursor.close()
                    
                    with connections['APPSDATA'].cursor() as cursor:
                        
                        sql_truncate = "truncate table MERCH_ORDER_COLOR_DT"
                        cursor.execute(sql_truncate)
                        
                        for row in data:
                            
                            insert_sql = """ insert into MERCH_ORDER_COLOR_DT(STYLE_NO, ORDER_NO, ITEM_CODE, ORDER_COLOR, PATT_ADJ_QUANTITY) 
                                                values(%s,%s,%s,%s,%s) """
                                                
                            # Preprocess the row (convert Decimal if needed)
                            for key, value in row.items():
                                if isinstance(value, Decimal):
                                    row[key] = float(value)  # Convert Decimal to float
                        
                            # Ensure all 34 values are passed
                            cursor.execute(insert_sql, [
                                row['STYLE_NO'], row['ORDER_NO'], row['ITEM_CODE'], row['ORDER_COLOR'], row['PATT_ADJ_QUANTITY'],
                            ])
        
            if call == 'Order_Mt':
                with connections['ORACLE'].cursor() as cursor:
                    sql_oracle = """ select ORDER_NO, GROUP_CODE, MERCHANDISER from ORDER_MT
                                        where ORDER_NO LIKE '%ISH/F-38/%' """
                    
                    cursor.execute(sql_oracle)
                    data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    cursor.close()
                    
                    with connections['APPSDATA'].cursor() as cursor:
                        
                        sql_truncate = "truncate table ORDER_MT"
                        cursor.execute(sql_truncate)
                        
                        for row in data:
                            
                            insert_sql = """ insert into ORDER_MT(ORDER_NO, GROUP_CODE, MERCHANDISER) 
                                                values(%s,%s,%s) """
                                                
                            # Preprocess the row (convert Decimal if needed)
                            for key, value in row.items():
                                if isinstance(value, Decimal):
                                    row[key] = float(value)  # Convert Decimal to float
                        

                            cursor.execute(insert_sql, [
                                row['ORDER_NO'], row['GROUP_CODE'], row['MERCHANDISER']
                            ])
                            
                            
            if call == 'Style_Replacement':
                
                with connections['ORACLE'].cursor() as cursor:
                
                    sql_replacement = """ SELECT TRIM(BUYER_CODE) AS BUYER_CODE, STYLE_NO, ORDER_NO  
                                                FROM ORDER_ST_MT WHERE SAVE_DATE BETWEEN %s AND %s AND SHIPPED_STATUS = 'I' """
                                                
                    cursor.execute(sql_replacement, (from_date, to_date))
                    replacement_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

                    cursor.close()
                
                                
                with connection.cursor() as cursor:  
                    
                    for row in replacement_data:
                        
                        sql_1 = """ SELECT * FROM ORDER_ST_MT_LOG WHERE ORDER_NO = %s """
                        cursor.execute(sql_1, (row['ORDER_NO'], ))
                        saved_style = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        if saved_style:
                            Saved_Order = saved_style[0]['ORDER_NO']
                            Saved_Style = saved_style[0]['LATEST_STYLE_NO']
                            
                            if row['ORDER_NO'] == Saved_Order and row['STYLE_NO'] != Saved_Style:
                                print('FAKUHFAKJKAJFKJAK')
                                sql_update = """ UPDATE ORDER_ST_MT_LOG SET LATEST_STYLE_NO = %s, IS_REPLACED = 1 WHERE ORDER_NO = %s """
                                cursor.execute(sql_update, (row['STYLE_NO'], row['ORDER_NO']))
                        else:
                            
                            sql_insert = """ INSERT INTO ORDER_ST_MT_LOG(BUYER_CODE, STYLE_NO, ORDER_NO, LATEST_STYLE_NO, ENTRY_ON) 
                                                Values (%s, %s, %s, %s, %s) """
                            cursor.execute(sql_insert, (row['BUYER_CODE'], row['STYLE_NO'], row['ORDER_NO'], row['STYLE_NO'], entry_on))
                     
            
            if call == 'get_excel':
                
                with connections['ORACLE'].cursor() as cursor:
                
                    sql_2 = """ SELECT TRIM(BUYER_CODE) AS BUYER_CODE, STYLE_NO, ORDER_NO  
                                                FROM ORDER_ST_MT WHERE SAVE_DATE BETWEEN %s AND %s AND SHIPPED_STATUS = 'I' """
                                                
                    cursor.execute(sql_2, (from_date, to_date))
                    replacement_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    cursor.close()

                    order_no_list = [row['ORDER_NO'] for row in replacement_data]
                    order_no_str = ', '.join(f"'{o}'" for o in order_no_list)
                    
                with connection.cursor() as cursor:
                    
                    sql_7 = f""" SELECT * FROM  ORDER_ST_MT_LOG where ORDER_NO IN ({order_no_str}) """
                    cursor.execute(sql_7)
                    replace_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    cursor.close()
                    
                try:
                    
                    img_max_size = (90, 90)
                    cell_height = 80
                    cell_width = 30
                    
                    headers = ['S No', 'BUYER_CODE', 'STYLE_NO', 'ORDER_NO', 'LATEST_STYLE_NO', 'IS_REPLACED']
                    
                    img_index = []

                    datas = [[idx + 1,  row['BUYER_CODE'],row['STYLE_NO'],row['ORDER_NO'],row['LATEST_STYLE_NO'],'REPLACED' if row['IS_REPLACED'] else ''] for idx, row in enumerate(replace_data)]
                    
                    # # 👉 Assign the return value to excel_buffer
                    excel_buffer = Export_Excel(datas, headers, image_indixes= img_index, max_size = img_max_size, img_cell_width = cell_width, img_cell_height = cell_height)
                    excel_buffer.seek(0)

                    response = HttpResponse(
                        excel_buffer.getvalue(),
                        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                    )
                    response['Content-Disposition'] = 'attachment; filename="style_replacement.xlsx"'
                    return response

                except Exception as e:
                    return JsonResponse({"error": str(e)})
                    
                
        
        context = {
            'main_buttons':True,
            'show_input_block':True,
            'from_date': from_date,
            'to_date': to_date,
        }
        
        return render(request,'services.html',context)
    
    def post(self,request):
                     
        return redirect('ServicesPage')