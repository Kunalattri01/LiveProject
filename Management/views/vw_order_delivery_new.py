from django.views import View
from django.shortcuts import render , redirect
from django.db import connections
import datetime
from Database.models import *
from django.db.models import F
import json
from django.http import JsonResponse, HttpResponse
from io import BytesIO
from ..utility import Generated_Excel

class OrderDeliveryNewView(View):
    def get(self,request):
        
        from_date =  request.GET.get('from_date') or datetime.datetime.now().date() - datetime.timedelta(30)
        to_date =  request.GET.get('to_date') or datetime.datetime.now().date() 
        main_buyer_code  = request.GET.get('buyer') 
        
        dropdown_buyers = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",
            user_id = request.session.get('userid')).values(apps_buyer_code = F("buyer_code__app_buyer_code"),
                buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')

        with connections['ORACLE'].cursor() as cursor:
            
            sql_report = f"""
                            SELECT B.BUYER_NAME,TRIM(MT.BUYER_CODE) AS BUYER_CODE,MT.BUYER_STYLE,MT.BUYER_ORDER ,MT.STYLE_NO, MT.ORDER_NO, 
                            ---(SELECT STYLE_GROUP FROM STYLE_MT WHERE STYLE_NO=MT.STYLE_NO) STYLE_TYPE , 
                            TO_DATE(MT.DELIVERY_DATE,'YYYY-MM-DD HH24:MI:SS') DELIVERY_DATE
                            ,MIN(DT.SHIP_DATE ) ACTUAL_DELV
                            ,DT.PO_BO_NO,
                            DT.SHIP_DATE,
                            MT.SHIPPED_STATUS,
                            TO_CHAR(SHIP_DATE, 'MON-YY') AS formatted_date
                            ,OMT.MERCHANDISER, MT.DUE_SEASON, MT.DUE_YEAR 
                            ,TO_DATE(MT.ORDER_DATE,'YYYY-MM-DD HH24:MI:SS') ORDER_DATE, TO_CHAR(MT.CANCEL_DATE) CANCEL_DATE, 
                            nvl(SUM(DT.QUANTITY),0) * DECODE(MT.CANCEL_DATE, NULL, 1, 0) QUANTITY, mt.CURRENCY_CODE
                            ,DECODE((SELECT NVL(MAX(RATE),0)
                                        FROM OM_SIZERATE_DT WHERE ORDER_NO=MT.ORDER_NO AND STYLE_NO=MT.STYLE_NO),0,
                            (SELECT NVL(MAX(RATE),0) FROM STYLE_MT WHERE STYLE_NO=MT.STYLE_NO)
                            ,(SELECT NVL(MAX(RATE),0)
                                        FROM OM_SIZERATE_DT WHERE ORDER_NO=MT.ORDER_NO AND STYLE_NO=MT.STYLE_NO)) RATE
                            ,to_char((nvl(SUM(DT.QUANTITY),0) * (SELECT NVL(MAX(RATE),0) FROM STYLE_MT WHERE STYLE_NO=MT.STYLE_NO) * DECODE(MT.CANCEL_DATE, NULL, 1, 0)), 'FM9,9999,999') FOB_VALUE  
                            ,(select conversion_rate from  currency_conversion_mt
                            WHERE  TRIM(UPPER(month))=TRIM(TO_CHAR(SYSDATE, 'MONTH')) AND YEAR=TO_CHAR(sysdate,'YYYY') and currency_code=MT.CURRENCY_CODE) conversion_rate   
                            ,to_char((nvl(SUM(DT.QUANTITY),0) * (SELECT NVL(MAX(RATE),0) FROM STYLE_MT WHERE STYLE_NO=MT.STYLE_NO) * DECODE(MT.CANCEL_DATE, NULL, 1, 0)) *
                            (select conversion_rate from  currency_conversion_mt
                            WHERE  TRIM(UPPER(month))=TRIM(TO_CHAR(SYSDATE, 'MONTH')) AND YEAR=TO_CHAR(sysdate,'YYYY') and currency_code=MT.CURRENCY_CODE), 'FM99,99,99,99,999') AS INR_VALUE
                            FROM ORDER_ST_MT MT,ORDER_DT DT,BUYER_MT B,Order_MT OMT WHERE
                            (TRIM(MT.BUYER_CODE) = '{main_buyer_code}' OR '{main_buyer_code}' IS NULL) -- Allow all buyers if no buyer code is selected
                            AND TRIM(MT.BUYER_CODE) = TRIM(B.BUYER_CODE) and TRIM(MT.BUYER_CODE) <> 'DUMMY'
                            AND MT.STYLE_NO=DT.STYLE_NO(+) 
                            AND MT.ORDER_NO=DT.ORDER_NO(+) 
                            AND MT.ORDER_NO=OMT.ORDER_NO 
                            ---AND MT.SHIPPED_STATUS = 'I'
                            AND MT.CANCEL_DATE IS NULL
                            AND DT.SHIP_DATE>=TO_DATE('{from_date}', 'YYYY-MM-DD')
                            AND  DT.SHIP_DATE<=TO_DATE('{to_date}', 'YYYY-MM-DD')
                            GROUP BY (B.BUYER_NAME,MT.BUYER_STYLE,MT.BUYER_ORDER, DT.SHIP_DATE,DT.PO_BO_NO,MT.STYLE_NO,MT.BUYER_CODE, MT.ORDER_NO, MT.DELIVERY_DATE, OMT.MERCHANDISER, MT.DUE_SEASON, MT.DUE_YEAR, MT.ORDER_DATE, MT.CANCEL_DATE, mt.CURRENCY_CODE,DT.SHIP_DATE,MT.SHIPPED_STATUS)
                            ORDER BY TO_DATE(TO_CHAR(DT.SHIP_DATE, 'MON-YY'), 'MON-YY'),1 """
             
            cursor.execute(sql_report)
           
            report_data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
            def indian_format(number):
                if isinstance(number, str):
                    number = number.replace(',', '')
                
                try:
                    # Convert number to a string, handle potential decimal numbers
                    number = str(int(float(number)))
                except (ValueError, TypeError):
                    return number  # Return original value if there's an error

                # Prepare the result
                if len(number) <= 3:
                    return number  # If the number has 3 or fewer digits, return it as is

                # Split into last three digits and the rest
                last_three_digits = number[-3:]  # Get last three digits
                remaining_digits = number[:-3]  # Get all but the last three digits
                # updated_remaining_digits = remaining_digits.replace(',', '')  # Remove this , comma from the remaining_digits

                # Add commas for the Indian numbering system
                if remaining_digits:
                    # Add commas for every two digits in the remaining part
                    remaining_digits = remaining_digits[::-1]  # Reverse the remaining digits for easier processing
                    groups = [remaining_digits[i:i+2] for i in range(0, len(remaining_digits), 2)]  # Group every 2 digits
                    result = ','.join(groups)[::-1]  # Join and reverse back to original order
                    result += ',' + last_three_digits  # Combine with last three digits
                else:
                    result = last_three_digits

                return result  # Return the formatted number
            
            # ============================== [ Query For Graph ] ===============
            # graph_sql = f"""SELECT 
            #         B.BUYER_NAME,
            #         TO_CHAR(DT.SHIP_DATE, 'MON-YY') AS formatted_date
            #     ----- ,TO_CHAR(MT.ORDER_DATE,'MON-YY') AS ORDER_DATE
                    
            #         ,SUM(
            #             NVL(DT.QUANTITY, 0)) AS QTY,
            #         -- FOB_VALUE Calculation
            #         SUM(
            #             NVL(DT.QUANTITY, 0) * 
            #             (SELECT NVL(MAX(RATE), 0) 
            #             FROM STYLE_MT 
            #             WHERE STYLE_NO = MT.STYLE_NO) * 
            #             DECODE(MT.CANCEL_DATE, NULL, 1, 0)
            #         ) AS FOB_VALUE,
                    
            #         -- INR_VALUE Calculation
            #         SUM(
            #             NVL(DT.QUANTITY, 0) * 
            #             (SELECT NVL(MAX(RATE), 0) 
            #             FROM STYLE_MT 
            #             WHERE STYLE_NO = MT.STYLE_NO) * 
            #             DECODE(MT.CANCEL_DATE, NULL, 1, 0) *
            #             (SELECT CONVERSION_RATE 
            #             FROM CURRENCY_CONVERSION_MT 
            #             WHERE TRIM(UPPER(MONTH)) = TRIM(TO_CHAR(SYSDATE, 'MONTH')) 
            #             AND YEAR = TO_CHAR(SYSDATE, 'YYYY') 
            #             AND CURRENCY_CODE = MT.CURRENCY_CODE)
            #         ) AS INR_VALUE

            #     FROM 
            #         ORDER_ST_MT MT
            #         JOIN ORDER_DT DT ON MT.STYLE_NO = DT.STYLE_NO (+) AND MT.ORDER_NO = DT.ORDER_NO (+)
            #         JOIN BUYER_MT B ON TRIM(MT.BUYER_CODE) = TRIM(B.BUYER_CODE)
            #         JOIN ORDER_MT OMT ON MT.ORDER_NO = OMT.ORDER_NO

            #     WHERE 
            #         (TRIM(MT.BUYER_CODE) = '{graph_buyer_code}' OR '{graph_buyer_code}' IS NULL)  -- Allow all buyers if no buyer code is selected
            #     AND 
            #         DT.SHIP_DATE >= TO_DATE('{from_date}', 'YYYY-MM-DD')
            #         AND DT.SHIP_DATE <= TO_DATE('{to_date}', 'YYYY-MM-DD')
            #         --- AND MT.SHIPPED_STATUS = 'I'
            #         AND MT.CANCEL_DATE IS NULL
            #     GROUP BY 
            #         B.BUYER_NAME, 
            #         TO_CHAR(DT.SHIP_DATE, 'MON-YY') -- Grouping by the formatted date
            #     ORDER BY 
            #         TO_DATE(TO_CHAR(DT.SHIP_DATE, 'MON-YY'), 'MON-YY') """
                    
            # cursor.execute(graph_sql)
            # graphical_data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()] 
            
            cursor.close()
            
        # =============================[ Data Coversion for the Graphs ] ================
        # graph_data = []
        
        # for row in graphical_data:
        #     is_exists = False
        #     for item in graph_data:
                
        #         if row['FORMATTED_DATE'] == item['FORMATTED_DATE']:
        #             is_exists = True
        #             item['INR_Sum'] += row['INR_VALUE']
        #             item['TOTAL_QUANTITY'] += row['QTY']
        #             item['FOB_Sum'] += row['FOB_VALUE']
                    
        #     if not is_exists:
        #         graph_data.append({
        #             'BUYER_NAME': row['BUYER_NAME'],
        #             'FORMATTED_DATE': row['FORMATTED_DATE'],
        #             'TOTAL_QUANTITY': int(row['QTY']),
        #             'INR_Sum': row['INR_VALUE'],
        #             'FOB_Sum': row['FOB_VALUE']
        #         })

        # delivery_date = [row['FORMATTED_DATE'] for row in graph_data]
        # quantity = [int(row['TOTAL_QUANTITY']) for row in graph_data]
        # inr_value = [int(row['INR_Sum']) for row in graph_data]
        
        # if graph_buyer_code:
        #     fob_value = [int(row['FOB_Sum']) for row in graph_data]
        # else:
        #     fob_value = []
        
        
        # ============================= [ Ajax for Data Fetch ] =============================================
        # main_data = []
        # month_format = []
        
        # if get:= request.GET.get('get'):
        #     if get == 'primary_data':

        #         total_Qty = 0
        #         total_fob = 0
        #         total_INR = 0
            
        #         for row in report_data:
                    
        #             total_Qty += row['QUANTITY']
        #             total_fob += float(row['FOB_VALUE'].replace(',',''))
        #             total_INR += float(row['INR_VALUE'].replace(',',''))
                    
        #             main_data.append(row)
                    
        #         main_data.append({
        #             'BUYER_NAME': 'Grand Total',
        #             'QUANTITY': total_Qty,
        #             'FOB_VALUE': total_fob,
        #             'INR_VALUE': total_INR,
        #         })

        #         return JsonResponse(main_data,safe=False)
                
        #     elif get == 'secondary_data':
                
        #         total_inr = 0
        #         total_fob = 0
        #         total_qty = 0
                
        #         if report_data:
        #             for row in report_data:
                        
        #                 total_inr += float(row['INR_VALUE'].replace(',', ''))
        #                 total_fob += float(row['FOB_VALUE'].replace(',', ''))
        #                 total_qty += int(row['QUANTITY'])
                        
        #                 is_same = False
        #                 for item in month_format:
        #                     if row['FORMATTED_DATE'] == item['FORMATTED_DATE']:
        #                         is_same = True
        #                         item['QTY'] += row['QUANTITY']
        #                         item['INR_VALUE'] += float(row['INR_VALUE'].replace(',', ''))
        #                         item['FOB_VALUE'] += float(row['FOB_VALUE'].replace(',', ''))
                        
        #                 if not is_same:
        #                     month_format.append({
        #                         'FORMATTED_DATE' : row['FORMATTED_DATE'],
        #                         'QTY' : row['QUANTITY'],
        #                         'INR_VALUE' : float(row['INR_VALUE'].replace(',', '')),
        #                         'FOB_VALUE' : float(row['FOB_VALUE'].replace(',', '')),
        #                     })  
                            
        #             # Optional: Add a total summary if needed
        #             month_format.append({
        #                 'FORMATTED_DATE': 'GRAND TOTAL',
        #                 'Styling': 'bg-pink-100 font-bold text-pink-800 text-sm',
        #                 'QTY': total_qty,
        #                 'INR_VALUE': total_inr,
        #                 'FOB_VALUE': total_fob,
        #             })
                    
        #             return JsonResponse(month_format,safe=False)
                
        #     elif get == 'tertiary_data':
        #         result = []
                
        #         for row in report_data:
                    
        #             formatted_date = row['FORMATTED_DATE']
        #             buyer_name = row['BUYER_NAME']
        #             qty = row['QUANTITY']
        #             fob = float(row['FOB_VALUE'].replace(',', ''))
        #             inr = float(row['INR_VALUE'].replace(',', ''))

        #             is_exists = False

        #             for item in result:
        #                 existing_date = list(item.keys())[0]

        #                 if existing_date == formatted_date:
        #                     is_exists = True
        #                     buyers = item[existing_date]

        #                     # Remove existing total row if present
        #                     if buyers and buyers[-1].get('IS_TOTAL'):
        #                         total_row = buyers.pop()
        #                     else:
        #                         total_row = {
        #                             'BUYER_CODE': '',
        #                             'BUYER_NAME': 'Grand Total',
        #                             'QUANTITY': 0,
        #                             'FOB_VALUE': 0.0,
        #                             'INR_VALUE': 0.0,
        #                             'IS_TOTAL': True
        #                         }

        #                     buyer_found = False
        #                     for buyer in buyers:
        #                         if buyer['BUYER_CODE'] == row['BUYER_CODE']:
        #                             buyer['QUANTITY'] += qty
        #                             buyer['FOB_VALUE'] = float(buyer['FOB_VALUE']) + fob
        #                             buyer['INR_VALUE'] = float(buyer['INR_VALUE']) + inr
        #                             buyer_found = True
        #                             break

        #                     if not buyer_found:
        #                         buyers.append({
        #                             'BUYER_CODE': row['BUYER_CODE'],
        #                             'BUYER_NAME': buyer_name,
        #                             'QUANTITY': qty,
        #                             'FOB_VALUE': fob,
        #                             'INR_VALUE': inr
        #                         })

        #                     # Recalculate total
        #                     total_qty = 0
        #                     total_fob = 0.0
        #                     total_inr = 0.0

        #                     for buyer in buyers:
        #                         total_qty += buyer['QUANTITY']
        #                         total_fob += float(buyer['FOB_VALUE'])
        #                         total_inr += float(buyer['INR_VALUE'])

        #                     total_row['QUANTITY'] = total_qty
        #                     total_row['FOB_VALUE'] = total_fob
        #                     total_row['INR_VALUE'] = total_inr

        #                     buyers.append(total_row)
        #                     break

        #             if not is_exists:
        #                 result.append({
        #                     formatted_date: [
        #                         {
        #                             'BUYER_CODE': row['BUYER_CODE'],
        #                             'BUYER_NAME': buyer_name,
        #                             'QUANTITY': qty,
        #                             'FOB_VALUE': fob,
        #                             'INR_VALUE': inr
        #                         },
        #                         {
        #                             'BUYER_CODE': '',
        #                             'BUYER_NAME': 'Grand Total',
        #                             'QUANTITY': qty,
        #                             'FOB_VALUE': fob,
        #                             'INR_VALUE': inr,
        #                             'IS_TOTAL': True
        #                         }
        #                     ]
        #                 })
     
        #         return JsonResponse(result,safe=False)
        
        # ====================== [ Main Data ] ====================
        main_data = []
        
        if report_data:
            
            total_Qty = 0
            total_fob = 0
            total_INR = 0
        
            for row in report_data:
                
                total_Qty += row['QUANTITY']
                total_fob += float(row['FOB_VALUE'].replace(',',''))
                total_INR += float(row['INR_VALUE'].replace(',',''))
                
                main_data.append(row)
                
            main_data.append({
                'BUYER_NAME': 'Grand Total',
                'QUANTITY': indian_format(total_Qty),
                'FOB_VALUE': indian_format(total_fob),
                'INR_VALUE': indian_format(total_INR),
            })
        
        
        # ========================[ Secondary Table Data ] =================
        month_format = []        
        
        if report_data:
            total_inr = 0
            total_fob = 0
            total_qty = 0
            
            for row in report_data:
                
                total_inr += float(row['INR_VALUE'].replace(',', ''))
                total_fob += float(row['FOB_VALUE'].replace(',', ''))
                total_qty += int(row['QUANTITY'])
                
                is_same = False
                for item in month_format:
                    if row['FORMATTED_DATE'] == item['FORMATTED_DATE']:
                        is_same = True
                        item['QTY'] += row['QUANTITY']
                        item['INR_VALUE'] += float(row['INR_VALUE'].replace(',', ''))
                        item['FOB_VALUE'] += float(row['FOB_VALUE'].replace(',', ''))
                
                if not is_same:
                    month_format.append({
                        'FORMATTED_DATE' : row['FORMATTED_DATE'],
                        'QTY' : row['QUANTITY'],
                        'INR_VALUE' : float(row['INR_VALUE'].replace(',', '')),
                        'FOB_VALUE' : float(row['FOB_VALUE'].replace(',', '')),
                    })  
                    
            # Optional: Add a total summary if needed
            month_format.append({
                'FORMATTED_DATE': 'GRAND TOTAL',
                'Styling': 'bg-pink-100 font-bold text-pink-800 text-sm',
                'QTY': total_qty,
                'INR_VALUE': total_inr,
                'FOB_VALUE': total_fob,
            })
        
        # ============================= [ Data for the Tertiary Table ] ===================
        result = []
        
        for row in report_data:
            
            formatted_date = row['FORMATTED_DATE']
            buyer_name = row['BUYER_NAME']
            qty = row['QUANTITY']
            fob = float(row['FOB_VALUE'].replace(',', ''))
            inr = float(row['INR_VALUE'].replace(',', ''))

            is_exists = False

            for item in result:
                existing_date = list(item.keys())[0]

                if existing_date == formatted_date:
                    is_exists = True
                    buyers = item[existing_date]

                    # Remove existing total row if present
                    if buyers and buyers[-1].get('IS_TOTAL'):
                        total_row = buyers.pop()
                    else:
                        total_row = {
                            'BUYER_CODE': '',
                            'BUYER_NAME': 'Grand Total',
                            'QUANTITY': 0,
                            'FOB_VALUE': 0.0,
                            'INR_VALUE': 0.0,
                            'IS_TOTAL': True
                        }

                    buyer_found = False
                    for buyer in buyers:
                        if buyer['BUYER_CODE'] == row['BUYER_CODE']:
                            buyer['QUANTITY'] += qty
                            buyer['FOB_VALUE'] = float(buyer['FOB_VALUE']) + fob
                            buyer['INR_VALUE'] = float(buyer['INR_VALUE']) + inr
                            buyer_found = True
                            break

                    if not buyer_found:
                        buyers.append({
                            'BUYER_CODE': row['BUYER_CODE'],
                            'BUYER_NAME': buyer_name,
                            'QUANTITY': qty,
                            'FOB_VALUE': fob,
                            'INR_VALUE': inr
                        })

                    # Recalculate total
                    total_qty = 0
                    total_fob = 0.0
                    total_inr = 0.0

                    for buyer in buyers:
                        total_qty += buyer['QUANTITY']
                        total_fob += float(buyer['FOB_VALUE'])
                        total_inr += float(buyer['INR_VALUE'])

                    total_row['QUANTITY'] = total_qty
                    total_row['FOB_VALUE'] = total_fob
                    total_row['INR_VALUE'] = total_inr

                    buyers.append(total_row)
                    break

            if not is_exists:
                result.append({
                    formatted_date: [
                        {
                            'BUYER_CODE': row['BUYER_CODE'],
                            'BUYER_NAME': buyer_name,
                            'QUANTITY': qty,
                            'FOB_VALUE': fob,
                            'INR_VALUE': inr
                        },
                        {
                            'BUYER_CODE': '',
                            'BUYER_NAME': 'Grand Total',
                            'QUANTITY': qty,
                            'FOB_VALUE': fob,
                            'INR_VALUE': inr,
                            'IS_TOTAL': True
                        }
                    ]
                })

        # =================== [ Data Export To Excel ] =====================
        if call:= request.GET.get('call'):
            
            if call == 'get_primary':
                
                header = list(report_data[0].keys())
                data_values = [list(item.values()) for item in main_data]
                # data_values = [[format_value(value) for value in item.values()] for item in main_data]

                try:

                    # Use BytesIO to create in-memory Excel file
                    excel_buffer = BytesIO()
                    Generated_Excel(data_values, header, file_path=excel_buffer)
                    excel_buffer.seek(0)

                    response = HttpResponse(
                        excel_buffer.getvalue(),
                        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                    )
                    response['Content-Disposition'] = 'attachment; filename="Detailed_Delv_Report.xlsx"'
                    return response

                except Exception as e:
                    return JsonResponse({"error": str(e)})
                
                
            elif call == 'get_secondary':
                    
                header_2 = list(month_format[0].keys())
                month_values = [ [indian_format(v) for k, v in item.items() if k != 'Styling'] for item in month_format ]

                try:

                    # Use BytesIO to create in-memory Excel file
                    excel_buffer = BytesIO()
                    Generated_Excel(month_values, header_2, file_path=excel_buffer)
                    excel_buffer.seek(0)

                    response = HttpResponse(
                        excel_buffer.getvalue(),
                        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                    )
                    response['Content-Disposition'] = 'attachment; filename="Monthly_Delv_Report.xlsx"'
                    return response

                except Exception as e:
                    return JsonResponse({"error": str(e)})
                
                
            elif call == 'get_tertiary':
                excel_header = ['MONTH','BUYER_CODE', 'BUYER_NAME', 'QUANTITY', 'FOB_VALUE', 'INR_VALUE']
                # excel_data = [list(item.values()) for item in result]
                
                # Prepare data in the required format
                excel_data = []
                for new in result:

                    for month, buyers in new.items():
                        for buyer in buyers:
                            quantity = indian_format(buyer['QUANTITY'])
                            fob_value = indian_format(buyer['FOB_VALUE'])
                            inr_value = indian_format(buyer['INR_VALUE'])

                            # Ignore the 'IS_TOTAL' field if it exists
                            if 'IS_TOTAL' in buyer:
                                excel_data.append(['', buyer['BUYER_CODE'], buyer['BUYER_NAME'], quantity, fob_value, inr_value])
                            else:
                                excel_data.append([month, buyer['BUYER_CODE'], buyer['BUYER_NAME'], quantity, fob_value, inr_value])    

                try:

                    # Use BytesIO to create in-memory Excel file
                    excel_buffer = BytesIO()
                    Generated_Excel(excel_data, excel_header, file_path=excel_buffer)
                    excel_buffer.seek(0)

                    response = HttpResponse(
                        excel_buffer.getvalue(),
                        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                    )
                    response['Content-Disposition'] = 'attachment; filename="BuyerWise_Delv_Report.xlsx"'
                    return response

                except Exception as e:
                    return JsonResponse({"error": str(e)})
        
        
        search_indices = list(range(18))
        secondary_indices = list(range(4))
        tertiary_indices = list(range(5))
        
        context = {
            "main_buttons": True,
            'from_date': from_date,
            'to_date': to_date,
            'report_data': main_data,
            'monthly_report': month_format,
            'buyer_report': result,
            'search_indices': search_indices,
            'secondary_indices': secondary_indices,
            'tertiary_indices': tertiary_indices,
            "table_report": True,
            "secondary_report": True,
            "tertiary_report": True,
            'dropdown_buyers': dropdown_buyers,
            # "delivery_date":json.dumps(delivery_date),
            # "quantity":json.dumps(quantity),
            # "fob_value":json.dumps(fob_value),
            # "inr_value":json.dumps(inr_value),
        }
        return render(request,'order_delivery_new.html',context)
    
    def post(self,request):
        return redirect('OrderDeliveryNewPage')