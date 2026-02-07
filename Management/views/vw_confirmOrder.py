from django.views import View
from django.shortcuts import render , redirect
from django.db import connections
from django.db.models import F
from datetime import datetime, timedelta
import json
from django.http import JsonResponse, HttpResponse
from ..utility import Generated_Excel
from django.http import HttpResponse
from openpyxl import Workbook
from io import BytesIO
from Database.models import *

class ConfirmOrderView(View):
    def get(self, request):
        
        
        from_date =  request.GET.get('from_date') or datetime.now().date() - timedelta(30)
        to_date =  request.GET.get('to_date') or datetime.now().date() 
        buyer_code = request.GET.get('buyer')
        
        dropdown_buyers = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",
            user_id = request.session.get('userid')).values(apps_buyer_code = F("buyer_code__app_buyer_code"),
                buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
        
              
        # ========================= [ Oracle Connection ] ============================
        with connections['ORACLE'].cursor() as cursor:
                        
            # ========================= [Report Data Query] ================================
            sql = f""" SELECT B.BUYER_NAME, TRIM(MT.BUYER_CODE) AS BUYER_CODE, MT.STYLE_NO, MT.ORDER_NO, 
                        (SELECT STYLE_GROUP FROM STYLE_MT WHERE STYLE_NO=MT.STYLE_NO) STYLE_TYPE, 
                        TO_DATE(MT.DELIVERY_DATE,'YYYY-MM-DD HH24:MI:SS') DELIVERY_DATE, OMT.MERCHANDISER, MT.DUE_SEASON, MT.DUE_YEAR 
                        ,TO_DATE(MT.ORDER_DATE,'YYYY-MM-DD HH24:MI:SS') ORDER_DATE, TO_CHAR(MT.CANCEL_DATE) CANCEL_DATE, 
                        TO_CHAR(MT.ORDER_DATE, 'MON-YY') AS formatted_date,
                        nvl(SUM(DT.QUANTITY),0) * DECODE(MT.CANCEL_DATE, NULL, 1, 0) QUANTITY, mt.CURRENCY_CODE
                        ,DECODE((SELECT NVL(MAX(RATE),0)
                                    FROM OM_SIZERATE_DT WHERE ORDER_NO=MT.ORDER_NO AND STYLE_NO=MT.STYLE_NO),0,
                        (SELECT NVL(MAX(RATE),0) FROM STYLE_MT WHERE STYLE_NO=MT.STYLE_NO)
                        ,(SELECT NVL(MAX(RATE),0)
                                    FROM OM_SIZERATE_DT WHERE ORDER_NO=MT.ORDER_NO AND STYLE_NO=MT.STYLE_NO)) RATE
                        ,to_char((nvl(SUM(DT.QUANTITY),0) * (SELECT NVL(MAX(RATE),0) FROM STYLE_MT WHERE STYLE_NO=MT.STYLE_NO) * DECODE(MT.CANCEL_DATE, NULL, 1, 0)), 'FM9,9999,99,999') FOB_VALUE  
                        ,(select conversion_rate from  currency_conversion_mt
                        WHERE  TRIM(UPPER(month))=TRIM(TO_CHAR(SYSDATE, 'MONTH')) AND YEAR=TO_CHAR(sysdate,'YYYY') and currency_code=MT.CURRENCY_CODE) conversion_rate   
                        ,to_char((nvl(SUM(DT.QUANTITY),0) * (SELECT NVL(MAX(RATE),0) FROM STYLE_MT WHERE STYLE_NO=MT.STYLE_NO) * DECODE(MT.CANCEL_DATE, NULL, 1, 0)) *
                        (select conversion_rate from  currency_conversion_mt
                        WHERE  TRIM(UPPER(month))=TRIM(TO_CHAR(SYSDATE, 'MONTH')) AND YEAR=TO_CHAR(sysdate,'YYYY') and currency_code=MT.CURRENCY_CODE), 'FM99,99,99,99,999') AS INR_VALUE
                        FROM ORDER_ST_MT MT,ORDER_DT DT,BUYER_MT B,Order_MT OMT WHERE
                        (TRIM(MT.BUYER_CODE) = '{buyer_code}' OR '{buyer_code}' IS NULL) -- Allow all buyers if no buyer code is selected
                        AND TRIM(MT.BUYER_CODE) = TRIM(B.BUYER_CODE) AND TRIM(MT.BUYER_CODE) <> 'DUMMY'
                        AND MT.STYLE_NO=DT.STYLE_NO(+)  
                        AND MT.ORDER_NO=DT.ORDER_NO(+) 
                        AND MT.ORDER_NO=OMT.ORDER_NO 
                        ---AND MT.SHIPPED_STATUS = 'I'
                        AND MT.CANCEL_DATE IS NULL
                        AND MT.ORDER_DATE>=TO_DATE('{from_date}', 'YYYY-MM-DD')
                        AND  MT.ORDER_DATE<=TO_DATE('{to_date}', 'YYYY-MM-DD')
                        GROUP BY (B.BUYER_NAME, MT.STYLE_NO,MT.BUYER_CODE, MT.ORDER_NO, MT.DELIVERY_DATE, OMT.MERCHANDISER, MT.DUE_SEASON, MT.DUE_YEAR, MT.ORDER_DATE, MT.CANCEL_DATE, mt.CURRENCY_CODE)
                        ORDER BY MT.DELIVERY_DATE """
            cursor.execute(sql) 
            data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
            
            
            def indian_format(number):
                
                if isinstance(number, str):
                    number = number.replace(',', '')
                
                try:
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

                return result  # Return the formatted numberindian_format)(

            
            main_data = []
            grand_total = []
            
            if data:
                
                total_Qty = 0
                total_fob = 0
                total_INR = 0
                
                for row in data:
                    
                    total_Qty += row['QUANTITY']
                    total_fob += float(row['FOB_VALUE'].replace(',',''))
                    total_INR += float(row['INR_VALUE'].replace(',',''))
                    
                    main_data.append({
                        'BUYER_NAME': row['BUYER_NAME'],
                        'BUYER_CODE': row['BUYER_CODE'],
                        'STYLE_NO': row['STYLE_NO'],
                        'ORDER_NO': row['ORDER_NO'],
                        'STYLE_TYPE':row['STYLE_TYPE'],
                        'DELIVERY_DATE': row['DELIVERY_DATE'],
                        'MERCHANDISER': row['MERCHANDISER'],
                        'DUE_SEASON': row['DUE_SEASON'],
                        'DUE_YEAR': row['DUE_YEAR'],
                        'ORDER_DATE': row['ORDER_DATE'],
                        'CANCEL_DATE': row['CANCEL_DATE'],
                        'FORMATTED_DATE': row['FORMATTED_DATE'],
                        'QUANTITY': row['QUANTITY'],
                        'CURRENCY_CODE': row['CURRENCY_CODE'],
                        'RATE': row['RATE'],
                        'FOB_VALUE': row['FOB_VALUE'],
                        'CONVERSION_RATE': row['CONVERSION_RATE'],
                        'INR_VALUE': row['INR_VALUE'],
                    })
                
                main_data.append({                    
                    'BUYER_NAME': 'Grand Total',
                    'BUYER_CODE': '',
                    'STYLE_NO': '',
                    'ORDER_NO': '',
                    'STYLE_TYPE':'',
                    'DELIVERY_DATE': '',
                    'MERCHANDISER': '',
                    'DUE_SEASON': '',
                    'DUE_YEAR': '',
                    'ORDER_DATE': '',
                    'CANCEL_DATE': '',
                    'FORMATTED_DATE': '',
                    'QUANTITY': indian_format(total_Qty),
                    'CURRENCY_CODE': '',
                    'RATE': '',
                    'FOB_VALUE': indian_format(total_fob),
                    'CONVERSION_RATE': '',
                    'INR_VALUE': indian_format(total_INR),
                })       
                
                grand_total.append({
                    'BUYER_NAME': 'Grand Total',
                    'QUANTITY': indian_format(total_Qty),
                    'FOB_VALUE': indian_format(total_fob),
                    'INR_VALUE': indian_format(total_INR),
                })
                            
                                   
            # ================================ [ Monthly BuyerWise Data Conversion ] ==============================
            result = []
            
            for row in data:
                
                formatted_date = row['FORMATTED_DATE']
                buyer_code = row['BUYER_CODE']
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
                            if buyer['BUYER_CODE'] == buyer_code:
                                buyer['QUANTITY'] += qty
                                buyer['FOB_VALUE'] += fob
                                buyer['INR_VALUE'] += inr
                                buyer_found = True
                                break

                        if not buyer_found:
                            buyers.append({
                                'BUYER_CODE': buyer_code,
                                'BUYER_NAME': buyer_name,
                                'QUANTITY': qty,
                                'FOB_VALUE': fob,
                                'INR_VALUE': inr
                            })

                        # Recalculate total
                        for buyer in buyers:
                            total_row['QUANTITY'] += buyer['QUANTITY']
                            total_row['FOB_VALUE'] += buyer['FOB_VALUE']
                            total_row['INR_VALUE'] += buyer['INR_VALUE']

                        buyers.append(total_row)
                        break

                if not is_exists:
                    result.append({
                        formatted_date: [
                            {
                                'BUYER_CODE': buyer_code,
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
            
            # ================================= [ Month Data Conversion ] ===============================
            month_data = []
            
            total_inr = 0
            total_fob = 0
            total_qty = 0
            
            if data:
                for row in data:
                    
                    # Update totals
                    total_inr += float(row['INR_VALUE'].replace(',', ''))
                    total_fob += float(row['FOB_VALUE'].replace(',', ''))
                    total_qty += int(row['QUANTITY'])

                    is_same = False
                    for item in month_data:
                        if row['FORMATTED_DATE'] == item['FORMATTED_DATE']:
                            is_same = True
                            item['QTY'] += int(row['QUANTITY'])
                            item['INR_VALUE'] += float(row['INR_VALUE'].replace(',', ''))
                            item['FOB_VALUE'] += float(row['FOB_VALUE'].replace(',', ''))
                    
                    if not is_same:
                        month_data.append({
                            'FORMATTED_DATE' : row['FORMATTED_DATE'],
                            'QTY' : int(row['QUANTITY']),
                            'INR_VALUE' : float(row['INR_VALUE'].replace(',', '')),
                            'FOB_VALUE' : float(row['FOB_VALUE'].replace(',', '')),
                        })
                        
                # Optional: Add a total summary if needed
                month_data.append({
                    'FORMATTED_DATE': 'GRAND TOTAL',
                    'Styling': 'bg-pink-100 font-bold text-pink-800 text-sm',
                    'QTY': total_qty,
                    'INR_VALUE': total_inr,
                    'FOB_VALUE': total_fob,
                })
                
                
            # -------------------------- [ To Export Excel ] --------------------------------------
            if call:= request.GET.get('call'):
                
                if call == 'get_primary':
                    
                    header = list(data[0].keys())
                    data_values = [list(item.values()) for item in main_data]

                    try:

                        # Use BytesIO to create in-memory Excel file
                        excel_buffer = BytesIO()
                        Generated_Excel(data_values, header, file_path=excel_buffer)
                        excel_buffer.seek(0)

                        response = HttpResponse(
                            excel_buffer.getvalue(),
                            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                        )
                        response['Content-Disposition'] = 'attachment; filename="Booking_Detail.xlsx"'
                        return response

                    except Exception as e:
                        return JsonResponse({"error": str(e)})
                    
                elif call == 'get_secondary':
                     
                    header_2 = list(month_data[0].keys())
                    month_values = [ [indian_format(v) for k, v in item.items() if k != 'Styling'] for item in month_data ]

                    try:

                        # Use BytesIO to create in-memory Excel file
                        excel_buffer = BytesIO()
                        Generated_Excel(month_values, header_2, file_path=excel_buffer)
                        excel_buffer.seek(0)

                        response = HttpResponse(
                            excel_buffer.getvalue(),
                            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                        )
                        response['Content-Disposition'] = 'attachment; filename="Booking_Month_Report.xlsx"'
                        return response

                    except Exception as e:
                        return JsonResponse({"error": str(e)})
                    
                    
                elif call == 'get_tertiary':
                    
                    excel_header = ['MONTH','BUYER_CODE', 'BUYER_NAME', 'QUANTITY', 'FOB_VALUE', 'INR_VALUE']
                    excel_data = []
                    
                    for month_data in result:
                        for month, buyers in month_data.items():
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
                        response['Content-Disposition'] = 'attachment; filename="Booking_Buyer_Report.xlsx"'
                        return response

                    except Exception as e:
                        return JsonResponse({"error": str(e)})
                  
                  
        # --------------------- [ Graph Data Conversion ] --------------------------
            graph_data = []
            
            for row in data:
                is_exists = False
                for item in graph_data:
                    
                    if row['BUYER_CODE'] == item['BUYER_CODE']:
                        is_exists = True
                        
                        item['INR_sum'] += float(row['INR_VALUE'].replace(',', ''))
                        item['TOTAL_QUANTITY'] += int(row['QUANTITY'])
                        
                if not is_exists:
                    graph_data.append({
                        'BUYER_CODE': row['BUYER_CODE'],
                        'BUYER_NAME': row['BUYER_NAME'], 
                        'INR_sum': float(row['INR_VALUE'].replace(',', '')),
                        'TOTAL_QUANTITY': int(row['QUANTITY'])
                    })
                    
            buyer_names = [row['BUYER_NAME'] for row in graph_data]
            INR_sum = [float(row['INR_sum']) for row in graph_data]
            quantity_sum = [int(row['TOTAL_QUANTITY']) for row in graph_data]

        
        search_indices = list(range(17))
        secondary_indices = list(range(4))
        tertiary_indices = list(range(5))
        
        context = {
            "main_buttons": True,
            "from_date": from_date,
            "to_date": to_date,
            "data": main_data,
            "grand_total": grand_total,
            "month_report": month_data,
            "buyer_report": result,
            "table_report": True,
            "secondary_report": True,
            "tertiary_report": True,
            "dropdown_buyers": dropdown_buyers,
            "INR_sum": json.dumps(INR_sum), 
            "buyer_names": json.dumps(buyer_names),
            "quantity_sum": json.dumps(quantity_sum),
            'base_rights':  request.base_rights,
            'search_indices': search_indices,
            'secondary_indices':  secondary_indices,
            'tertiary_indices':  tertiary_indices,
        }
        
        return render(request,"ConfirmOrder.html", context)
    
    def post(self , request):
        
        return redirect("ConfirmOrderPage")