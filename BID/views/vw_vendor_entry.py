from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from datetime import datetime
from django.contrib import messages
from django.core.signing import Signer, BadSignature
from django.core.mail import send_mail
from django.conf import settings
from decimal import Decimal
from django.utils.dateparse import parse_datetime
import json

class VendorEntryView(View):
    def get(self,request):
        
        encrypted_bid_code = request.GET.get('bid_code')
        encrypted_vendor_code = request.GET.get('vendor_code')
        
        signer = Signer()
        
        bid_code = signer.unsign(encrypted_bid_code)
        vendor_code = signer.unsign(encrypted_vendor_code)
        
        with connection.cursor() as cursor:
            
            sql_1 = """ select ISNULL(MAX(Chances_Count),0) as Chances_Count from Bid_Vendor_Rate where bid_code = %s and vendor_code = %s """
            cursor.execute(sql_1,(bid_code,vendor_code))
            chances_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
                        
            data = """ select top 1 Cat_Code, Expected_Delv_Date, Bid_Sub_Deadline, CAST(Entry_On as date) as Entry_On from BidPostEntry where Bid_Code = %s """
            cursor.execute(data,(bid_code,))
            head_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            deadline = [row['Bid_Sub_Deadline'] for row in head_data][0]
            cat_code = [row['Cat_Code'] for row in head_data][0]
            deadline_str = deadline.strftime("%Y-%m-%d %H:%M:%S")
            
            # to show the input field and other to the vendor to fill the details
            sql = """ SELECT P.Bid_Code, P.Row_Id, V.Vendor_Code, V.Vendor_Name, P.Image,  P.Cat_Code,  C.Cat_Name, P.Sub_Cat_Code, S.Sub_Cat_Name, 
                            P.Item,  P.Brand,  P.Quality, P.Qty,  P.Color,  P.Size, R.Quoted_Rate, R.Vendor_Rate, R.Revised_Vendor_Rate, 
                            R.Vendor_Remark, P.Remark as Ishman_Remark, 
                            ---P.Expected_Delv_Date, P.Bid_Sub_Deadline,P.Entry_On,
                            
                            -- Rank Calculation: Ensure proper ordering and avoid skipping ranks
                            CASE 
                                WHEN R.Vendor_Rate IS NULL THEN 0  -- If no rate, assign rank 0
                                ELSE 
                                    (SELECT COUNT(DISTINCT R2.Vendor_Rate) 
                                    FROM bid_vendor_Rate R2 
                                    WHERE R2.Bid_Code = P.Bid_Code 
                                    AND R2.Row_Id = P.Row_Id 
                                    AND R2.Vendor_Rate IS NOT NULL 
                                    AND R2.Vendor_Rate < R.Vendor_Rate) + 1
                            END AS Rank
                        FROM BID_Vendor V
                        
                        CROSS JOIN  BidPostEntry P  
                        LEFT JOIN bid_vendor_Rate R ON V.Vendor_Code = R.Vendor_Code AND P.Bid_Code = R.Bid_Code AND P.Row_Id = R.Row_Id
                        join Bid_Category C on P.Cat_Code = C.Cat_Code
                        left join Bid_SubCategory S on P.Sub_Cat_Code = S.Sub_Cat_Code
                        
                        WHERE 
                            V.Category = %s AND P.Bid_Code = %s
                        ORDER BY 
                            V.Vendor_Name, P.Row_Id, Rank, V.Vendor_Code; """
                            
            cursor.execute(sql,(cat_code,bid_code))
            bid_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            result = [row for row in bid_data if row['Vendor_Code'] == int(vendor_code)]  # Corrected Filtering
                       
            # cursor.close()
            
        context = {
            'bid_data': result,
            'head_data': head_data,
            'deadline': json.dumps(deadline_str),
            'chances_used': chances_data,
        }
        
        return render(request,'vendor_entry.html',context)
    
    def post(self,request):
        
        encrypted_bid_code = request.GET.get('bid_code')
        encrypted_vendor_code = request.GET.get('vendor_code')       

        signer = Signer()
        
        bid_code = signer.unsign(encrypted_bid_code)
        vendor_code = signer.unsign(encrypted_vendor_code)
        
        current_date = datetime.now()
        rows = int(request.POST.get('bid_rows', 30))
        changes = int(request.POST.get('Chances_Count'))

        success_flag = False
        update_flag = False
        exceed_flag = False
        revised_flag = False
        revised_error_flag = False
        deadline_flag = False
        
        with connection.cursor() as cursor:
            
            bid_deadline = """ select Bid_Sub_Deadline from BidPostEntry where Check_Bid_Deadline = 1 and Bid_Code = %s """
            cursor.execute(bid_deadline,(bid_code,))
            deadline = cursor.fetchone()
            
            if deadline:
                deadline =  deadline[0]
                # print('deadline',deadline)
                
            sql_2 = """ select ISNULL(MAX(Chances_Count),0) as Chances_Count from Bid_Vendor_Rate where bid_code = %s and vendor_code = %s """
            cursor.execute(sql_2,(bid_code,vendor_code))
            Chances_Count = int(cursor.fetchone()[0]) + 1
            
            for i in range(rows):
                
                row_id = request.POST.get(f'row_id_{i+1}')
                vendor_price = request.POST.get(f'vendor_price_{i+1}')
                vendor_remark = request.POST.get(f'vendor_remark_{i+1}')
                revised_price = request.POST.get(f'revised_price_{i+1}')
            
                if (vendor_price or vendor_remark):
                    
                    if not deadline or (deadline > current_date):
                    
                        # print('vendor_price or vendor_remark')
                        check = """ select * from Bid_Vendor_Rate where Bid_Code = %s and Vendor_Code = %s and Row_Id = %s order by Row_Id  """
                        cursor.execute(check,(bid_code, vendor_code, row_id))
                        is_exists = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                                            
                        if not is_exists:
                            # print('not is_exists')
                                                        
                            insert = """ insert into Bid_Vendor_Rate(Bid_Code, Row_Id, Vendor_Rate, Vendor_Remark, Vendor_Code, Chances_Count, Entry_On) 
                                            values(%s, %s, %s, %s, %s, %s, %s) """
                                        
                            cursor.execute(insert,(bid_code, row_id, vendor_price, vendor_remark, vendor_code, Chances_Count, current_date))
                            success_flag = True
                            
                        else:
                            # print('not is_exists else')
                            check_limit = """ select * from Bid_Vendor_Rate where Bid_Code = %s and Vendor_Code = %s and Row_Id = %s 
                                                    and Rate_history_2 is not null order by Row_Id  """
                            cursor.execute(check_limit,(bid_code, vendor_code, row_id))
                            is_exceeds = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                            
                            if not is_exceeds and changes < 3:
                                # print('not exceeds')
                                update = """ UPDATE Bid_Vendor_Rate 
                                                SET Vendor_Rate = %s,
                                                    Vendor_Remark = %s,
                                                    Chances_Count = Chances_Count + 1,
                                                    Rate_history_1 = CASE 
                                                                        WHEN Rate_history_1 IS NULL THEN Vendor_Rate 
                                                                        ELSE Rate_history_1 
                                                                    END,
                                                    Rate_history_2 = CASE 
                                                                        WHEN Rate_history_1 IS NOT NULL AND Rate_history_2 IS NULL THEN Vendor_Rate 
                                                                        ELSE Rate_history_2 
                                                                    END,
                                                                    
                                                    Remarks_History_1 = CASE 
                                                                        WHEN Remarks_History_1 IS NULL THEN Vendor_Remark 
                                                                        ELSE Remarks_History_1 
                                                                    END,
                                                    Remarks_History_2 = CASE 
                                                                        WHEN Rate_history_1 IS NOT NULL AND Remarks_History_2 IS NULL THEN Vendor_Remark 
                                                                        ELSE Remarks_History_2 
                                                                    END
                                                WHERE Bid_Code = %s 
                                                AND Row_Id = %s 
                                                AND Vendor_Code = %s; """
                                cursor.execute(update,(vendor_price, vendor_remark, bid_code, row_id, vendor_code))            
                                update_flag = True
                                
                            else:
                                # print('exceeds')
                                exceed_flag = True
                                
                    else:
                        deadline_flag = True

                elif revised_price :
                    
                        is_quoted = """ select * from Bid_Vendor_Rate where Bid_Code = %s and Vendor_Code = %s and Row_Id = %s 
                                                and Quoted_Rate is not null and Revised_Vendor_Rate is null order by Row_Id """
                                                
                        cursor.execute(is_quoted,(bid_code, vendor_code, row_id))
                        
                        quoted = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        if quoted:
                        
                            update = """ update Bid_Vendor_Rate set Revised_Vendor_Rate = %s, Vendor_Remark = %s where Bid_Code = %s 
                                            and Vendor_Code = %s and Row_Id = %s """
                            cursor.execute(update,(revised_price,vendor_remark,bid_code,vendor_code,row_id))
                            print('elif14')
                            revised_flag = True
                        
                        else:
                            revised_error_flag = True
                            

            if success_flag or update_flag or revised_flag:
                
                # =============================== [ mail Sending Start Here ] ==============================          
                # get_saved = """ SELECT 
                #         M.Bid_Code,
                #         P.Row_Id,
                #         M.Vendor_Code,
                #         V.Vendor_Name,
                #         P.Item,
                #         P.Qty,
                #         P.UOM_Id,
                #         U.UOM,
                #         R.Vendor_Rate,
                #         R.Rate_History_1,
                #         R.Rate_History_2,
                #         R.Revised_Vendor_Rate as Revised_Price,
                #         R.Quoted_Rate as Ishman_Price,
                #         R.Vendor_Remark
                #     FROM BidPostEntry P
                #     LEFT JOIN Bid_Mail_Status M ON P.Bid_Code = M.Bid_Code and M.Mail_Status = 1
                #     LEFT JOIN BID_Vendor V ON M.Vendor_Code = V.Vendor_Code
                #     LEFT JOIN Bid_Vendor_Rate R ON M.Bid_Code = R.Bid_Code AND M.Vendor_Code = R.Vendor_Code AND P.Row_Id = R.Row_Id
                #     JOIN UOM U on P.UOM_Id = U.Id
                #     WHERE P.Bid_Code = %s """      
                
                
                get_saved = """ SELECT 
                                    M.Bid_Code,
                                    P.Row_Id,
                                    M.Vendor_Code,
                                    V.Vendor_Name,
                                    P.Item,
                                    P.Qty,
                                    P.UOM_Id,
                                    U.UOM,
                                    R.Vendor_Rate,
                                    R.Rate_History_1,
                                    R.Rate_History_2,
                                    R.Revised_Vendor_Rate AS Revised_Price,
                                    R.Quoted_Rate AS Ishman_Price,
                                    LEAST(R.Vendor_Rate, R.Revised_Vendor_Rate) AS Min_Price,
                                    MIN(LEAST(R.Vendor_Rate, R.Revised_Vendor_Rate)) OVER (PARTITION BY P.Item) AS Item_Min_Price,
                                    'bg-green-100' AS COLOR_NAME,
                                    R.Vendor_Remark
                                FROM 
                                    BidPostEntry P
                                LEFT JOIN 
                                    Bid_Mail_Status M ON P.Bid_Code = M.Bid_Code AND M.Mail_Status = 1
                                LEFT JOIN 
                                    BID_Vendor V ON M.Vendor_Code = V.Vendor_Code
                                LEFT JOIN 
                                    Bid_Vendor_Rate R ON M.Bid_Code = R.Bid_Code AND M.Vendor_Code = R.Vendor_Code AND P.Row_Id = R.Row_Id
                                JOIN 
                                    UOM U ON P.UOM_Id = U.Id
                                WHERE 
                                    P.Bid_Code = %s """         
                    
                cursor.execute(get_saved, (bid_code,))
                saved_bid = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                # print('saved_bid',saved_bid)
                management = """ select Email from MANAGEMENT_MAIL_MT where MENU_CODE = 'MU0109' and active = 1 """
                cursor.execute(management)
                management_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                management_mails = [email.strip() for row in management_data if row.get('Email') for email in row['Email'].split(',')]
                            
                #  ========================== [ Thead Data Generation for the mail ] =====================
                head = []
                
                for row in saved_bid:
                    is_exists = False
                    for item  in head:
                        if row['Item'] in item:
                        # if row['Item'] == item[row['Item']]:
                            is_exists = True
                            break
                            
                    if not is_exists:
                        head.append({
                            row['Item']: [{ 
                                'latest': 'Latest Price',
                                'Second': 'Second Price',
                                'First': 'First Price',
                                'Ishman': 'Ishman Price',
                                'Revised': 'Revised Price'
                            }] ,
                            'Qty': row['Qty'],
                            'UOM': row['UOM']
                        })
                        
                # print('----',head)    
                #  ========================== [ Tbody Data Generation for the mail ] =====================
                tbody = []

                for row in saved_bid:
                    vendor_name = row['Vendor_Name']
                    is_same = False
                    
                    # Decide the cell color based on the price match
                    color_name = ''
                    if row.get('Item_Min_Price') is not None and row.get('Min_Price') is not None:
                        if row['Item_Min_Price'] == row['Min_Price']:
                            color_name = 'bg-green-100'
                    
                    for item in tbody:
                        existing_vendor_name = next((key for key in item if key != 'Vendor_Code'), None)
                        if existing_vendor_name and vendor_name == existing_vendor_name:
                            item[existing_vendor_name].append({
                                'Item': row['Item'],
                                'latest': row['Vendor_Rate'],
                                'Second': row['Rate_History_2'],
                                'First': row['Rate_History_1'],
                                'Ishman': row['Ishman_Price'],
                                'Revised': row['Revised_Price'],
                                'Min_Price': row['Min_Price'],
                                'Item_Min_Price': row['Item_Min_Price'],
                                'color_name': color_name,
                            })
                            is_same = True
                            break

                    if not is_same:
                        tbody.append({
                            'Vendor_Code': row['Vendor_Code'],
                            row['Vendor_Name']: [{
                                'Item': row['Item'],
                                'latest': row['Vendor_Rate'],
                                'Second': row['Rate_History_2'],
                                'First': row['Rate_History_1'],
                                'Ishman': row['Ishman_Price'],
                                'Revised': row['Revised_Price'],
                                'Min_Price': row['Min_Price'],
                                'Item_Min_Price': row['Item_Min_Price'],
                                'color_name': color_name,
                            }]
                        })
                        
                print('tbody',tbody)
                
                def format_rate(value):
                    try:
                        return f"{float(value):,.2f}"
                    except (TypeError, ValueError):
                        return '-'
                
                html = """ 
                <html>
                        <body>
                            <p><strong>Dear Sir,</strong></p>
                            <p>We would like to inform you that a vendor has successfully submitted a bid in the system. Below are the details:</p>
                            
                            <table border='1' cellpadding='5' cellspacing='0' style='border-collapse: collapse; font-size: 12px; text-align: center;'>
                                <thead style="background-color: #e5e7eb;">
                                    <tr>
                                        <th rowspan = "2">Vendors</th>
                                        """
                        
                # First header row:                        
                for item in head:
                    for item_name, details in item.items():
                        
                        if item_name not in ['Qty', 'UOM']:
                            html += f""" <th colspan = "5"> {item_name} <br> ( {item['Qty']} {item['UOM']} ) </th> """
                            # print(item_name)
                            # print(details)
                            
                        
                html += """ </tr><tr> """
                
                # Second header row: sub-columns (latest, second...) under each item
                for item in head:
                    for item_name, details in item.items():
                        if item_name not in ['Qty', 'UOM']:
                            for sub_col in details[0].keys():
                                html += f"<th>{sub_col}</th>"

                html += "</tr></thead>" # Start second row Details 
                
                html += "<tbody>"

                # tbody for mail 
                for row in tbody:
                    for vendor, rates in row.items():
                        if vendor != 'Vendor_Code':
                            html += f"<tr><td>{vendor}</td>"

                            for rate_dtls in rates:
                                
                                # color = rate_dtls.get('color_name', '') if rate_dtls.get('Item_Min_Price') == rate_dtls.get('Min_Price') else ''
                                
                                # if rate_dtls.get('Item_Min_Price') == rate_dtls.get('Min_Price'): 
                                
                                #     revised_color = 'bg-green-100' if rate_dtls.get('latest') < rate_dtls.get('Revised') else '' 
                                #     latest_color = 'bg-green-100' if rate_dtls.get('latest') > rate_dtls.get('Revised') else '' 

                                item_min = rate_dtls.get('Item_Min_Price')
                                min_price = rate_dtls.get('Min_Price')
                                
                                revised_color = ''
                                latest_color = ''

                                if item_min is not None and min_price is not None and item_min == min_price:
                                    latest = rate_dtls.get('latest')
                                    revised = rate_dtls.get('Revised')

                                    # if latest is not None and revised is not None:
                                    if latest == item_min:
                                        latest_color = 'background-color: #d1fae5;'
                                    elif revised == item_min:
                                        revised_color = 'background-color: #d1fae5;'



                                html += f"<td style='{latest_color}' >{format_rate(rate_dtls.get('latest'))}</td>"
                                html += f"<td>{format_rate(rate_dtls.get('Second'))}</td>"
                                html += f"<td>{format_rate(rate_dtls.get('First'))}</td>"
                                html += f"<td>{format_rate(rate_dtls.get('Ishman'))}</td>"
                                html += f"<td style='{revised_color}'>{format_rate(rate_dtls.get('Revised'))}</td>"

                            html += "</tr>"
                
                send_mail(
                    subject='New Vendor Bid Submission',
                    message="A vendor has submitted a bid in the system. Please review the details.",
                    from_email=settings.EMAIL_HOST_USER,
                    recipient_list= management_mails,
                    fail_silently=False,
                    html_message=html
                )

            cursor.close()

                                        
            if success_flag:
                messages.success(request, "Bid Rates have been saved successfully!")

            elif update_flag:
                # print('elif 1')
                messages.success(request, "You have updated your price for the selected item.")
                
            elif exceed_flag:
                # print('elif 1')
                messages.warning(request, "You have exceeds all the chances to update the rate for the items")
                
            elif revised_flag:
                # print('elif 1')
                messages.success(request, "You have successfully submitted the revised rate")
                
            elif revised_error_flag:
                # print('elif 1')
                messages.warning(request, "Ishman Still Not provide the Quoted Rate or you already submitted")
                
            elif deadline_flag:
                # print('elif 1')
                messages.warning(request, "Sorry! But the time limit to submit the rate passed already")
                
            
            return redirect(f"{request.path}?bid_code={encrypted_bid_code}&vendor_code={encrypted_vendor_code}")               
            
            # ================================= [ Format 1 Starts ] ============================
                # head = []
                # for row in saved_bid:
                #     if not any(item.get(row['Vendor_Name']) for item in head):
                #         head.append({
                #             row['Vendor_Name']: [
                #                 {'Rate_1': row['R1']},
                #                 {'Rate_2': row['R2']},
                #                 {'Rate_3': row['R3']},
                #                 {'Revised_Rate': row['Revised_Price']},
                #                 {'Ishman_Price': row['Ishman_Price']},
                #             ]
                #         })
                # print('head',head)
                # table = {}

                # for row in saved_bid:
                #     if row['Item'] not in table:
                #         table[row['Item']] = {
                #             "Qty": row["Qty"],
                #             "UOM": row["UOM"],
                #             "Vendors": []
                #         }

                #     # Check if vendor already exists
                #     existing_vendor = next((vendor for vendor in table[row['Item']]["Vendors"] if row['Vendor_Code'] in vendor), None)

                #     vendor_data = {
                #         "R1": row["R1"],
                #         "R2": row["R2"],
                #         "R3": row["R3"],
                #         "Ishman_Price": row["Ishman_Price"],
                #         "Revised_Price": row["Revised_Price"],
                #     }

                #     if existing_vendor:
                #         existing_vendor[row["Vendor_Code"]].append(vendor_data)
                #     else:
                #         table[row['Item']]["Vendors"].append({row["Vendor_Code"]: [vendor_data]})

                # # Convert dictionary to list
                # table_list = [{"Item": item, "Qty": details["Qty"], "UOM": details["UOM"], "Vendors": details["Vendors"]} for item, details in table.items()]

                # print(table_list)

                # html = """ 
                # <html>
                #     <body>
                #         <p><strong>Dear Sir,</strong></p>
                #         <p>We would like to inform you that a vendor has successfully submitted a bid in the system. Below are the details:</p>

                #         <table border='1' cellpadding='5' cellspacing='0' style='border-collapse: collapse; font-size: 12px; text-align: center;'>
                #             <thead style="background-color: #e5e7eb;">
                #                 <tr>
                #                     <th rowspan="2">Items</th>
                #                     <th rowspan="2">Qty</th>
                #                     <th rowspan="2">UOM</th>"""

                # # First row: Vendor Names with colspan=3
                # for vendor_info in head:
                #     vendor_name = list(vendor_info.keys())[0]  # Extract vendor name
                #     html += f"<th colspan='5'>{vendor_name}</th>"

                # html += "</tr><tr>"  # Start second row for R1, R2, and R3 headers

                # # Second row: R1, R2, R3 headers for each vendor
                # for _ in head:
                #     html += "<th>R1</th><th>R2</th><th>R3</th><th>Ishman Price</th><th>Revised Price</th>"

                # html += "</tr></thead><tbody>"

                # for item in table_list:
                #     html += "<tr>"
                #     html += f"<td style='font-weight: bold'>{item['Item']}</td>"

                #     # Format Qty with thousands separator
                #     formatted_qty = f"{item['Qty']:,}"
                #     html += f"<td>{formatted_qty}</td>"

                #     html += f"<td>{item['UOM']}</td>"

                #     # Extract all vendor rates for min rate calculation
                #     vendor_rates = []
                #     for vendor in item["Vendors"]:
                #         for vendor_code, rates in vendor.items():
                #             for rate_info in rates:
                #                 for key, rate_value in rate_info.items():
                #                     if isinstance(rate_value, (Decimal, int, float)):  # Ensure it's numeric
                #                         vendor_rates.append(float(rate_value))

                #     min_rate = min(vendor_rates) if vendor_rates else None  # Get the minimum rate

                #     # Display Vendor Rates
                #     for vendor in item["Vendors"]:
                #         for vendor_code, rates in vendor.items():
                #             rate_values = []
                #             for key in ["R1", "R2", "R3", "Ishman_Price", "Revised_Price"]:  # Ensure order of R1, R2, R3
                #                 rate_value = next((rate_info[key] for rate_info in rates if key in rate_info), "NA")
                #                 if isinstance(rate_value, (Decimal, int, float)):  # Ensure it's numeric
                #                     formatted_rate = f"{float(rate_value):,.2f}"  # Convert Decimal to float before formatting
                #                     style = "background-color: #d1fae5; font-weight: 700;" if float(rate_value) == min_rate else ""
                #                 else:
                #                     formatted_rate = "NA"
                #                     style = ""
                #                 rate_values.append(f"<td style='{style}'>{formatted_rate}</td>")
                #             html += "".join(rate_values)  # Append all rate values for the vendor

                #     html += "</tr>"

                # html += "</tbody></table></body></html>"
            # ================================= [ Format 1 Ends ] ============================

