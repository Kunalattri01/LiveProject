from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.http import JsonResponse
from datetime import datetime, timedelta
from django.core.mail import send_mail, EmailMessage
from django.core.signing import Signer
from django.conf import settings
import json

class BidReportView(View):
    def get(self,request):
        
        approved_on = datetime.now()
        approve_by = request.session.get('userid')
        from_date = request.GET.get('from_date') or datetime.now().date() - timedelta(30)
        to_date = request.GET.get('to_date') or datetime.now().date()
        bid_dtls = request.GET.get('bid_dtls')
        current_time = datetime.now()
        
        userid = request.session.get('userid')

        with connection.cursor() as cursor:
            
            get_saved = """ SELECT 
                    M.Bid_Code,
                    P.Row_Id,
                    M.Vendor_Code,
                    V.Vendor_Name,
                    P.Item,
                    P.Qty,
                    P.UOM_Id,
                    U.UOM,
                    R.Vendor_Rate as R3,
                    R.Rate_History_1 as R2,
                    R.Rate_History_2 R1,
                    R.Revised_Vendor_Rate,
                    R.Vendor_Remark
                FROM BidPostEntry P
                LEFT JOIN Bid_Mail_Status M ON P.Bid_Code = M.Bid_Code and M.Mail_Status = 1
                LEFT JOIN BID_Vendor V ON M.Vendor_Code = V.Vendor_Code
                LEFT JOIN Bid_Vendor_Rate R ON M.Bid_Code = R.Bid_Code AND M.Vendor_Code = R.Vendor_Code AND P.Row_Id = R.Row_Id
                JOIN UOM U on P.UOM_Id = U.Id
                WHERE P.Bid_Code = 'BID/040425/3' """
                
            cursor.execute(get_saved)
            saved_bid = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            # cursor.close()

            table = {}

            for row in saved_bid:
                if row['Item'] not in table:
                    table[row['Item']] = {
                        "Qty": row["Qty"],
                        "UOM": row["UOM"],
                        "Vendors": []
                    }

                # Check if vendor already exists
                existing_vendor = next((vendor for vendor in table[row['Item']]["Vendors"] if row['Vendor_Code'] in vendor), None)

                vendor_data = {
                    "R1": row["R1"],
                    "R2": row["R2"],
                    "R3": row["R3"],
                }

                if existing_vendor:
                    existing_vendor[row["Vendor_Code"]].append(vendor_data)
                else:
                    table[row['Item']]["Vendors"].append({row["Vendor_Code"]: [vendor_data]})

            # Convert dictionary to list
            table_list = [{"Item": item, "Qty": details["Qty"], "UOM": details["UOM"], "Vendors": details["Vendors"]} for item, details in table.items()]
            
            sql = """ select B.Id ,B.Bid_Type
                        from GlobalPermissions G
                        join PermissionList P on G.Menu_Code = P.Menu_Code and G.Perm_Code = P.Perm_Code
                        join BID_Type B on P.Perm_Name = B.BID_Type
                        where G.Perm_Type = 'Other' and G.Menu_Code ='MU0101' and G.User_Id = %s and G.Deleted = 0 """
            cursor.execute(sql,(userid,))
            dropdown_bidtype = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]

            rights = """ select P.Perm_Code, P.Perm_Name from PermissionList P
                            join GlobalPermissions G on P.Perm_Code = G.Perm_Code
                            where P.Menu_Code = 'MU0103' and G.Perm_Type = 'Other' and G.Deleted = 0 and P.Deleted = 0 and G.User_Id = %s """
                            
            cursor.execute(rights,(userid,))
            special_rights = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]         
            
            # sql = """ select COUNT(CASE when P.Bid_Code = V.Bid_Code and P.Row_Id = V.Row_Id then V.Entry_On END) as vendor_Response, 
            #                 P.Bid_Code, P.Row_Id, P.Image, P.Cat_Code, C.Cat_Name, P.Sub_Cat_Code, S.Sub_Cat_Name, P.Item, P.Style_No, P.Qty, P.UOM_Id,
                            
            #                 U.UOM, P.Quality, P.Approved_Status, P.Brand, P.Expected_Delv_Date, P.Entry_On  as Open_On, P.Approved_by as Closed_On, 
            #                 P.Color, P.Size, P.Remark, P.Entry_by, E.EmpName --,V.Approved_On as Close_Date
            #                 from BidPostEntry P
            #                 join Bid_Category C on P.Cat_Code = C.Cat_Code
            #                 left join Bid_SubCategory S on P.Sub_Cat_Code = S.Sub_Cat_Code
            #                 join UOM U on P.UOM_Id = U.Id
            #                 join EmployeeDetails E on P.Entry_by = E.EmpCode
            #                 left join Bid_Vendor_Rate V on P.Bid_Code = V.Bid_Code and P.Row_Id = V.Row_Id 
            #                 where 
            #                     P.Entry_On >= %s and P.Entry_On <= %s and P.BID_Type = %s
            #                 group by 
            #                     P.Bid_Code, P.Row_Id, P.Image, P.Cat_Code, C.Cat_Name, P.Sub_Cat_Code, S.Sub_Cat_Name, P.Item, P.Style_No, P.Qty, 
            #                     P.UOM_Id, U.UOM, P.Quality, P.Approved_Status, P.Brand, P.Expected_Delv_Date, P.Entry_On , P.Approved_by, P.Color, 
            #                     P.Size, P.Remark, P.Entry_by, E.EmpName --,V.Approved_On as Close_Date """
            
            
            
            sql = """ select COUNT(CASE when P.Bid_Code = V.Bid_Code and P.Row_Id = V.Row_Id then V.Entry_On END) as vendor_Response, 
                            P.Bid_Code, P.Row_Id, B.Buyer_Name, P.Image, P.Cat_Code, C.Cat_Name, P.Sub_Cat_Code, S.Sub_Cat_Name, P.Item, P.Style_No, P.Qty, P.UOM_Id,
                            U.UOM, P.Quality, P.Brand, P.Expected_Delv_Date, P.Entry_On  as Open_On, 
                            P.Color, P.Size, P.Remark, P.Entry_by, E.EmpName, P.Approved_Status as Closed_On, P.Approval_Rate
                            ---, V.Approved_On as Close_Date, P.Approved_Status, P.Approved_by as Closed_On,
                            from BidPostEntry P
                            join Bid_Category C on P.Cat_Code = C.Cat_Code
                            left join Bid_SubCategory S on P.Sub_Cat_Code = S.Sub_Cat_Code
                            join UOM U on P.UOM_Id = U.Id
                            join EmployeeDetails E on P.Entry_by = E.EmpCode
                            left join Bid_Vendor_Rate V on P.Bid_Code = V.Bid_Code and P.Row_Id = V.Row_Id
                            left join Buyer_Mt B on P.Buyer_Code = B.App_Buyer_Code
                            where 
                                CAST( P.Entry_On as Date ) >= %s and CAST(P.Entry_On as Date) <= %s and P.BID_Type = %s
                            group by 
                                P.Bid_Code, P.Row_Id, P.Image, P.Cat_Code, C.Cat_Name, P.Sub_Cat_Code, S.Sub_Cat_Name, P.Item, P.Style_No, P.Qty, 
                                P.UOM_Id, U.UOM, P.Quality,  P.Brand, P.Expected_Delv_Date, P.Entry_On ,  P.Color, 
                                P.Size, P.Remark, P.Entry_by, E.EmpName, B.Buyer_Name, P.Approved_Status, P.Approval_Rate
                                --, V.Approved_On, P.Approved_by, P.Approved_Status, P.Approval_Rate """

            cursor.execute(sql,(from_date, to_date, bid_dtls))
            details_report = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            print('details_report : ', details_report)  
            
            # Formating of the data to show in BID Details TAB  [ Do not Touch This ]
            result = []
            for row in details_report:
                is_exists = False
                for item in result:
                    if row['Bid_Code'] == item['Bid_Code']:
                        is_exists = True
                        # Append to existing lists
                        item['Images'].append({'Image': row['Image']})
                        item['Categories'].append({'Cat_Code': row['Cat_Code'], 'Cat_Name': row['Cat_Name']})
                        item['SubCategories'].append({'Sub_Cat_Code': row['Sub_Cat_Code'], 'Sub_Cat_Name': row['Sub_Cat_Name']})
                        item['items'].append({'Item': row['Item']})
                        item['Styles'].append({'Style_No': row['Style_No']})
                        item['Quantities'].append({'Qty': row['Qty']})
                        item['UOMs'].append({'UOM_Id': row['UOM_Id'], 'UOM': row['UOM']})
                        item['Qualties'].append({'Quality': row['Quality']})
                        item['Brands'].append({'Brand': row['Brand']})
                        item['Colors'].append({'Color': row['Color']})
                        item['Sizes'].append({'Size': row['Size']})
                        item['Remarks'].append({'Remark': row['Remark']})
                        item['Approval_Rate_Remarks'].append({'Approval_Rate': row['Approval_Rate']})
                        break
                        
                if not is_exists:
                    
                    all_closed = all(r['Closed_On'] for r in details_report if r['Bid_Code'] == row['Bid_Code'])
                    
                    result.append({
                        'vendor_Response': row['vendor_Response'],
                        'Bid_Code': row['Bid_Code'],
                        'Buyer_Name': row['Buyer_Name'],
                        'Images': [{ 'Image': row['Image'] }],
                        'Categories': [{'Cat_Code': row['Cat_Code'], 'Cat_Name': row['Cat_Name'] }],           
                        'SubCategories': [{'Sub_Cat_Code': row['Sub_Cat_Code'], 'Sub_Cat_Name': row['Sub_Cat_Name'] }],               
                        'items': [{'Item': row['Item'] }],
                        'Styles': [{'Style_No': row['Style_No'] }],
                        'Quantities': [{'Qty': row['Qty'] }],
                        'UOMs': [{'UOM_Id': row['UOM_Id'], 'UOM': row['UOM'] }],        
                        'Qualties': [{'Quality': row['Quality'] }],
                        # Approved_Status
                        'Brands': [{'Brand': row['Brand'] }],
                        'Expected_Delv_Date': row['Expected_Delv_Date'],
                        'Open_On': row['Open_On'],
                        'Closed_On': 1 if all_closed else 0,
                        'Colors': [ {'Color': row['Color']} ],
                        'Sizes':[{ 'Size': row['Size'] }],
                        'Remarks':[{ 'Remark': row['Remark'] }],
                        'Entry_by': row['EmpName'],
                        'Approval_Rate_Remarks' : [{ 'Approval_Rate': row['Approval_Rate'] }],
                        # 'Entry_dtls': [{'Entry_by': row['Entry_by'], 'EmpName': row['EmpName'] }],        
                    })
            if call:= request.GET.get('call'):
                
                if call == 'get_bidRate':
                    BidCode = request.GET.get('BidCode')

                    if BidCode:
                        
                        fetch = """ select P.Bid_Code,P.Row_Id, P.Style_No ,BV.Vendor_Code ,BV.Vendor_Name, B.Buyer_Name, M.Mail_Status, M.Mail_Count ,BV.Mobile_No 
                                        ,P.Cat_Code ,C.Cat_Name,
                                        P.Sub_Cat_Code ,S.Sub_Cat_Name ,P.Item ,P.Size ,P.Brand ,P.Quality ,P.Qty ,V.Vendor_Rate ,V.Vendor_Remark,
                                        V.Approved_Status ,CAST(V.Entry_On as Date) as Vendor_Entry_datetime ,V.Approved_On,
                                        V.Approved_by, E.EmpName ---, ISNULL(P.Approval_Rate, '') as Approval_Rate
                                        ,V.Quoted_Rate, V.Revised_Vendor_Rate,
                                        (
                                            SELECT TOP 1 P.Approval_Rate FROM Bid_Vendor_Rate VR 
											WHERE VR.Bid_Code = P.Bid_Code AND VR.Row_Id = P.Row_Id AND VR.Approved_Status = 1 
                                            AND bv.Vendor_Code = VR.Vendor_Code
                                        ) AS Approval_Rate
                                        from BidPostEntry P 
                                        join BID_Vendor BV on P.Cat_Code = BV.Category and BV.active = 1
                                        join Bid_Category C on P.Cat_Code = C.Cat_Code
                                        join Bid_Mail_Status M on P.Bid_Code = M.Bid_Code and BV.Vendor_Code = M.Vendor_Code
                                        left join Bid_SubCategory S on P.Sub_Cat_Code = S.Sub_Cat_Code
                                        left join Bid_Vendor_Rate V on P.Bid_Code = V.Bid_Code and P.Row_Id = V.Row_Id AND BV.Vendor_Code = V.Vendor_Code
                                        left join EmployeeDetails E on V.Approved_by = E.EmpCode
                                        left join Buyer_Mt B on P.Buyer_Code = B.App_Buyer_Code
                                        where P.Bid_Code = %s 
                                        ORDER BY
                                            P.Item,  -- Order by Item first
                                            CASE 
                                                WHEN V.Vendor_Rate IS NULL THEN 1 ELSE 0 
                                            END,  -- Push NULL Vendor_Rate to the end
                                            V.Vendor_Rate ASC -- Then order by Vendor_Rate in ascending order"""

                        cursor.execute(fetch,(BidCode,))
                        rate_result = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        # Formating of the data to show in the BID Rate Dropdown 
                        formatted_data = []
                        for row in rate_result:
                            is_exists = False
                            for item in formatted_data:
                                if row['Vendor_Code'] == item['Vendor_Code']:
                                    is_exists = True
                                    item['Styles'].append({ 'Style_No': row['Style_No'] })
                                    item['Categories'].append({ 'Cat_Code': row['Cat_Code'], 'Cat_Name': row['Cat_Name'] })
                                    item['SubCategories'].append({ 'Sub_Cat_Code': row['Sub_Cat_Code'], 'Sub_Cat_Name': row['Sub_Cat_Name'] })
                                    item['items'].append({ 'Item': row['Item'] })
                                    item['Sizes'].append({ 'Size': row['Size'] })
                                    
                                    item['Brands'].append({ 'Brand': row['Brand'] })
                                    item['Qualities'].append({ 'Quality': row['Quality'] })
                                    item['Quantites'].append({ 'Qty': row['Qty'] })
                                    item['Vendor_Rates'].append({ 'Vendor_Rate': row['Vendor_Rate'] })
                                    item['Ishman_Rates'].append({ 'Quoted_Rate': row['Quoted_Rate'] })
                                    item['Revised_Vendor_Rates'].append({ 'Revised_Vendor_Rate': row['Revised_Vendor_Rate'] })
                                    item['Vendor_Remarks'].append({'Vendor_Remark': row['Vendor_Remark']})
                                    item['apr_status'].append({'Approved_Status': row['Approved_Status']})
                                    item['Approval_Rate_Remarks'].append({'Approval_Rate': row['Approval_Rate']})
                                    # apr_status
                                    item['vendor_entrytime'].append({ 'Vendor_Entry_datetime' : row['Vendor_Entry_datetime'] })
                                    # item['approval_timing'].append({ 'Approved_On': row['Approved_On'] })
                                    break
                                    
                            if not is_exists:
                                formatted_data.append({
                                    'Bid_Code': row['Bid_Code'],
                                    'Row_Id': row['Bid_Code'], 
                                    'Vendor_Code': row['Vendor_Code'], 
                                    'Vendor_Name': row['Vendor_Name'], 
                                    'Buyer_Name': row['Buyer_Name'], 
                                    'Mail_Status': row['Mail_Status'], 
                                    'Mobile_No': row['Mobile_No'],
                                    'Styles': [{ 'Style_No': row['Style_No'] }],
                                    'Categories': [{ 'Cat_Code': row['Cat_Code'], 'Cat_Name': row['Cat_Name'] }],
                                    'SubCategories': [{'Sub_Cat_Code': row['Sub_Cat_Code'], 'Sub_Cat_Name': row['Sub_Cat_Name']}],
                                    'items': [{ 'Item': row['Item'] }],
                                    'Sizes': [{ 'Size': row['Size'] }],
                                    'Brands': [{ 'Brand': row['Brand'] }],
                                    'Qualities': [{'Quality': row['Quality']}],
                                    'Quantites': [{'Qty': row['Qty']}],
                                    'Vendor_Rates': [{'Vendor_Rate': row['Vendor_Rate']}],
                                    'Ishman_Rates': [{'Quoted_Rate': row['Quoted_Rate']}],
                                    'Revised_Vendor_Rates': [{'Revised_Vendor_Rate': row['Revised_Vendor_Rate']}],
                                    'Vendor_Remarks': [{'Vendor_Remark': row['Vendor_Remark']}],
                                    'Approved_Status': row['Approved_Status'],
                                    'apr_status': [{'Approved_Status': row['Approved_Status']}],
                                    'vendor_entrytime': [{ 'Vendor_Entry_datetime' : row['Vendor_Entry_datetime'] }],
                                    'Approval_Rate_Remarks': [{ 'Approval_Rate' : row['Approval_Rate'] }],
                                    'Approved_On': row['Approved_On'],
                                    'Approved_by': row['Approved_by'],
                                    'EmpName': row['EmpName'],
                                })
                        
                        return JsonResponse(formatted_data,safe=False)

                    else:
                        return JsonResponse([],safe=False)
                    
                elif call == 'get_ranking':
                    Bid_Code = request.GET.get('Bid_Code')
                    
                    if Bid_Code:
                        
                        ranking = """ select P.Bid_Code, P.Row_Id, P.Style_No, V.Vendor_Code, BV.Vendor_Name, P.Cat_Code, C.Cat_Name, P.Sub_Cat_Code,
                                        S.Sub_Cat_Name, P.Item, P.Size, P.Brand, P.Quality, P.Qty, V.Vendor_Remark, V.Approved_Status, 
                                        V.Entry_On as Vendor_Entry_datetime, V.Approved_On, V.Approved_by, E.EmpName, V.Vendor_Rate
                                        ,V.Quoted_Rate, V.Revised_Vendor_Rate,
                                        --- RANK() OVER (PARTITION BY P.Item ORDER BY COALESCE(V.Revised_Vendor_Rate, V.Vendor_Rate) ASC) AS Item_Rank
                                        DENSE_RANK() OVER (PARTITION BY P.Item, P.Size ORDER BY COALESCE(V.Revised_Vendor_Rate, V.Vendor_Rate) ASC) AS Item_Rank
                                        from BidPostEntry P
                                        join Bid_Vendor_Rate V on P.Bid_Code = V.Bid_Code and P.Row_Id = V.Row_Id
                                        join BID_Vendor BV on V.Vendor_Code = BV.Vendor_Code
                                        join Bid_Category C on P.Cat_Code = C.Cat_Code
                                        left join Bid_SubCategory S on P.Sub_Cat_Code = S.Sub_Cat_Code
                                        left join EmployeeDetails E on V.Approved_by = E.EmpCode
                                        where V.Bid_Code = %s
                                        order by P.Item,
                                        CASE WHEN 
                                        V.Vendor_Rate > V.Revised_Vendor_Rate AND V.Revised_Vendor_Rate IS NOT NULL THEN V.Revised_Vendor_Rate ELSE V.Vendor_Rate END, 
                                        BV.Vendor_Name """
                                        
                        cursor.execute(ranking,(Bid_Code,))
                        ranking_result = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(ranking_result,safe=False)

                    else:
                        return JsonResponse([],safe=False)
                
                elif call == 'get_mail_vendor':
                    bid = request.GET.get('bid')
                    
                    if bid:
                        fetch = """ select Cat_Code from BidPostEntry where Bid_Code = %s """
                        cursor.execute(fetch,(bid,))
                        record = cursor.fetchone()
                        record = record[0]
                        
                        if record:
                            get = """ select Vendor_Code,Vendor_Name from Bid_vendor where Category = %s """
                            cursor.execute(get,(record,))
                            vendor_dtls = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                            
                            return JsonResponse(vendor_dtls,safe=False)
                        
                elif call == 'bid_approve':
                    approvingBid = request.GET.get('BidCode')
                    # approvingRowId = request.GET.get('RowId')
                    VendorCode = request.GET.get('VendorCode')
                    
                    if approvingBid and VendorCode:
                        check = """ select * from Bid_Vendor_Rate where Bid_Code = %s and Approved_Status <> '0' 
                                        and Approved_by is not null and Approved_On is not null """
                                        
                        cursor.execute(check,(approvingBid,))
                        is_approve = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                         
                        bid_dtls = """ select * from Bid_Vendor_Rate where Bid_Code = %s and Vendor_Code = %s """
                        cursor.execute(bid_dtls,(approvingBid,VendorCode))
                        bid_exists = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        if not is_approve and bid_exists:
                            approve = """ update Bid_Vendor_Rate set Approved_Status = 1, Approved_by = %s, Approved_On = %s 
                                            where Bid_Code = %s and Vendor_Code = %s """
                                                            
                            cursor.execute(approve,(approve_by, approved_on, approvingBid, VendorCode))
                            
                            sql_bid_approve = """ update BidPostEntry set Approved_Status = 1 WHERE BID_CODE = %s """
                            cursor.execute(sql_bid_approve, (approvingBid, ))
                            
                            dtls = """ select V.Approved_by,E.EmpName, V.Approved_On 
                                        from Bid_Vendor_Rate V 
                                        join EmployeeDetails E on V.Approved_by = E.EmpCode
                                        where Bid_Code = %s and Vendor_Code = %s """
                            cursor.execute(dtls,(approvingBid, VendorCode))
                            approval_dlts = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                            
                            context = {
                                'Status': 1,
                                'Message': 'Approved Successfully',
                                'approval_dlts': approval_dlts
                            }
                            
                            return JsonResponse(context,safe=False)
                        
                        elif not bid_exists:
                            
                            context = {
                                'Status': 0,
                                'Message': 'Selected Vendor Doesnt Give any Bid to the Item',
                                'approval_dlts': None
                            }
                            
                            return JsonResponse(context,safe=False)
                        
                        else:
                            context = {
                                'Status': 0,
                                'Message': 'Approval already exists for the another vendor',
                                'approval_dlts': None
                            }
                            return JsonResponse(context,safe=False)
                        
                elif call == 'item_approve':
                    
                    bidcode = request.GET.get('BidCode')
                    vendorcode = request.GET.get('VendorCode')
                    rowid = request.GET.get('rowid')
                    finalRate = request.GET.get('finalRate')
                    
                    print('finalRate : ', finalRate)
                    
                    if bidcode and vendorcode and rowid:
                        
                            check = """ select * from Bid_Vendor_Rate where Bid_Code = %s and Row_Id = %s 
                                            and Approved_by is not null and Approved_On is not null and Approved_Status = 1 """
                                            
                            cursor.execute(check,(bidcode,rowid))
                            approved = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                            
                            if not approved:
                                
                                approve = """ update Bid_Vendor_Rate set Approved_Status = 1, Approved_by = %s, Approved_On = %s 
                                                    where Bid_Code = %s and Vendor_Code = %s and Row_Id = %s """
                                                    
                                cursor.execute(approve,(approve_by, approved_on, bidcode, vendorcode, rowid))
                                
                                
                                sql_approval_rate = """ update BidPostEntry set Approved_Status = 1, Approval_Rate = %s where Bid_Code = %s and Row_Id = %s """
                                cursor.execute(sql_approval_rate, (finalRate, bidcode, rowid))
                                
                                
                                dtls = """ select V.Approved_by, E.EmpName, V.Approved_On from Bid_Vendor_Rate V 
                                            join EmployeeDetails E on V.Approved_by = E.EmpCode
                                            where Bid_Code = %s and Vendor_Code = %s and Row_Id = %s """
                                cursor.execute(dtls,(bidcode, vendorcode, rowid))
                                approval_dlts = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                                
                                context = {
                                    'Status': 1,
                                    'Message': 'Approved Successfully',
                                    'approval_dlts': approval_dlts
                                }
                                
                                return JsonResponse(context,safe=False)
                                
                            else:
                                context = {
                                    'Status': 0,
                                    'Message': 'Item is already approved for another vendor',
                                    'approval_dlts': None
                                }
                                
                                return JsonResponse(context,safe=False)
                    
                    else:
                        context = {
                                'Status': 0,
                                'Message': 'Unable to update the approval status',
                                'approval_dlts': None
                        }
                        
                        return JsonResponse(context,safe=False)
                
    
                # elif call == 'send_mail':
                    
                #     mail_bidCode = request.GET.get('bid_code')
                #     vendors  = request.GET.get('vendors')
                    
                #     if vendors:
                #         # fetch = """ select Cat_Code from BidPostEntry where Bid_Code = %s  """
                #         # cursor.execute(fetch,(mail_bidCode,))
                #         # data = cursor.fetchone()
                #         # cat = data[0]
                        
                #         email = f""" select Email,Vendor_Code,Vendor_Name from BID_Vendor where Vendor_Code IN ({vendors}) """
                #         cursor.execute(email,)
                #         vendor_mails = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                                                
                #         subject = "Request for Quotation: Vendor Pricing Inquiry"

                #         signer = Signer()
                        
                #         for vendor in vendor_mails:
                            
                #             recipient_mails_list = [email.strip() for email in vendor['Email'].split(',')] if vendor['Email'] else []
                #             consting_vendor = vendor['Vendor_Code'] if vendor['Vendor_Code'] else 0

                #             # Encrypt bid_code and vendor_code before adding to the URL
                #             encrypted_bid_code = signer.sign(mail_bidCode)
                #             encrypted_vendor_code = signer.sign(str(consting_vendor))  # Convert to string before signing

                #             vendor_submission_url = f"http://125.22.15.154:9015/bid/vendor_entry/?bid_code={encrypted_bid_code}&vendor_code={encrypted_vendor_code}"

                #             html_message = f"""\ 
                #             <html>
                #                 <body style="margin: 0; padding: 15px; background-color: #f4f4f4; font-family: Arial, sans-serif;">
                #                     <table align="center" width="100%" style="max-width: 600px; background-color: #ffffff; padding: 25px; border-radius: 6px; box-shadow: 0px 4px 12px rgba(0, 0, 0, 0.1); border-collapse: collapse;">
                                        
                #                         <tr>
                #                             <td style="font-size: 14px; color: #444; line-height: 1.5; text-align: center;">
                #                                 <p>Dear Vendor,</p>
                #                                 <p>Please provide your best possible quotation for the requested items.</p>
                #                             </td>
                #                         </tr>

                #                         <tr>
                #                             <td style="text-align: center; padding: 10px;">
                #                                 <a href="{vendor_submission_url}" 
                #                                 style="background-color: #004085; color: #ffffff; padding: 8px; text-decoration: none; font-size: 14px; border-radius: 5px; display: inline-block;">
                #                                     Submit Quotation
                #                                 </a>
                #                             </td>
                #                         </tr>

                #                         <tr>
                #                             <td style="text-align: center; font-size: 13px; color: #666;">
                #                                 <p style="margin: 0;">Best Regards,</p>
                #                                 <p style="font-weight: bold; color: #004085; margin: 5px 0 0;">ISHMAN INTERNATIONAL</p>
                #                                 <p style="margin: 2px 0;"><a href="mailto:raising@ishman.com" style="color: #004085; text-decoration: none;">raising@ishman.com</a></p>
                #                                 <p style="margin: 0;">Phone: +91-XXXXXXXXXX</p>
                #                             </td>
                #                         </tr>

                #                         <tr>
                #                             <td style="text-align: center; font-size: 12px; color: #888; padding: 7px; border-top: 1px solid #ddd;">
                #                                 <p style="margin: 0;">&copy; 2024 Ishman International. All Rights Reserved.</p>
                #                             </td>
                #                         </tr>
                #                     </table>
                #                 </body>
                #             </html>
                #             """
                #             try:
                #                 if recipient_mails_list:  # Ensure emails exist before sending
                                    
                #                     # send_mail(
                #                     #     subject=subject,
                #                     #     message="",  # Plain text version (optional, leave empty if not needed)
                #                     #     from_email=settings.EMAIL_HOST_USER,
                #                     #     recipient_list= recipient_mails_list,
                #                     #     fail_silently=False,
                #                     #     html_message=html_message  # Ensure this parameter is used
                #                     # )
                                    
                #                     email_message = EmailMessage(
                #                         subject=subject,
                #                         body=html_message,
                #                         from_email=settings.EMAIL_HOST_USER,
                #                         to=recipient_mails_list,  # No direct recipients, only BCC
                #                         bcc=['erpimp@ishman.net'],  # Send email as BCC
                #                     )
                #                     email_message.content_subtype = "html"  # Set content type to HTML
                #                     email_message.send(fail_silently=False)
                                    
                #                     update = """ update Bid_Mail_Status set Mail_Status = 1, Mail_Count = Mail_Count + 1  where Bid_Code = %s and Vendor_Code = %s """
                #                     cursor.execute(update,(mail_bidCode,consting_vendor))
                                    
                #                     context = {
                #                             "status": "success", 
                #                             "message": "Mail sent successfully."
                #                     }
                                    
                #                     # Return success response
                #                     # return JsonResponse({"status": "success", "message": "Mail sent successfully."})
                                
                #                 else:
                                    
                #                     context = {
                #                         "status": "error", 
                #                         "message": "No recipient emails found."
                #                         }
                                
                #             except Exception as e:

                #                 # Return error response
                #                 return JsonResponse({"status": "error", "message": "Failed to send email.", "error": str(e)})
                            
                #         # management Mails
                #         vendor_names = [row['Vendor_Name'] for row in vendor_mails]
                #         vendor_count = len(vendor_mails)

                #         sql_9 = """ SELECT Item, Expected_Delv_Date, Qty, UOM_Id, U.UOM FROM BidPostEntry P
				# 						join UOM U on P.UOM_Id = U.Id
				# 						WHERE Bid_Code = %s """
                #         cursor.execute(sql_9, (mail_bidCode,))
                #         bid_dtls = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                #         items = [row['Item'] for row in bid_dtls]
                #         UOMS = [row['UOM'] for row in bid_dtls]
                #         quantities = [row['Qty'] for row in bid_dtls]
                #         delv = [row['Expected_Delv_Date'] for row in bid_dtls][0]

                #         # Start HTML Table
                #         html = """<html>
                #                     <body>
                #                         <p><strong> Dear Management Team, </strong></p>
        
                #                         <p>We would like to inform you that a new bid has been successfully generated in the system. Below are the details:</p>
                #                         <table border='1' cellpadding='5' cellspacing='0' style='border-collapse: collapse; font-size: 10px;'>
                #                             <thead style="background-color: #e5e7eb;">
                #                                 <tr>
                #                                     <th>Vendors</th>
                #                                     <th>Items</th>
                #                                     <th>Qty</th>
                #                                     <th>UOM</th>
                #                                     <th>Mail Send Date</th>
                #                                     <th>Deadline</th>
                #                                 </tr>
                #                             </thead>
                #                             <tbody>
                #                 """

                #         # Adding Vendor Names
                #         html += "<tr><td style='vertical-align: top;'><ul style='margin: 0; padding-left: 15px; list-style-type: disc;'>"
                #         for vendor in vendor_names:
                #             html += f"<li style='margin-left: 5px;'>{vendor}</li>"
                #         html += "</ul></td>"

                #         # Adding Items
                #         html += f"<td style='vertical-align: top;' rowspan='{vendor_count}'>"
                #         html += "<ul style='margin: 0; padding-left: 15px; list-style-type: disc;'>"
                #         for item in items:
                #             html += f"<li style='margin-left: 5px;'>{item}</li>"
                #         html += "</ul></td>"
                        
                #         # Adding Quantity
                #         html += f"<td style='vertical-align: top;' rowspan='{vendor_count}'>"
                #         html += "<ul style='margin: 0; padding-left: 15px; list-style-type: disc;'>"
                #         for qty in quantities:
                #             html += f"<li style='margin-left: 5px;'>{qty}</li>"
                #         html += "</ul></td>"
                        
                #         # Adding UOM
                #         html += f"<td style='vertical-align: top;' rowspan='{vendor_count}'>"
                #         html += "<ul style='margin: 0; padding-left: 15px; list-style-type: disc;'>"
                #         for uom in UOMS:
                #             html += f"<li style='margin-left: 5px;'>{uom}</li>"
                #         html += "</ul></td>"
                        
                #         html+= f"<td style='vertical-align: top; text-align: center;'>{datetime.now().date().strftime('%d-%b-%y')}</td>"
                        
                #         html+= f"<td style='vertical-align: top; text-align: center;'>{delv.strftime('%d-%b-%y')}</td>"

                #         # Closing the table
                #         html += """         </tr>
                #                         </tbody>
                #                     </table>
                #                 <p>Please review the bid and take the necessary actions as required. Let us know if you need any further information.</p>
        
                #                 <p>Best regards,</p>
                #             </body></html>
                #         """

                #         # Sending Email
                #         send_mail(
                #             subject='New Bid Generated',
                #             message="",  # Plain text version
                #             from_email=settings.EMAIL_HOST_USER,
                #             recipient_list=['munish@ishman.net'],
                #             fail_silently=False,
                #             html_message=html  # Ensure proper formatted HTML is sent
                #         )
                            
                #         return JsonResponse(context,safe=False)    
                
                 
                elif call == 'send_mail':
                    
                    mail_bidCode = request.GET.get('bid_code')
                    vendors  = request.GET.get('vendors')
                    
                    if vendors:
                        
                        email = f""" select Email,Vendor_Code,Vendor_Name from BID_Vendor where Vendor_Code IN ({vendors}) """
                        cursor.execute(email,)
                        vendor_mails = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                                                
                        subject = "Request for Quotation: Vendor Pricing Inquiry"

                        signer = Signer()
                        
                        for vendor in vendor_mails:
                            
                            recipient_mails_list = [email.strip() for email in vendor['Email'].split(',')] if vendor['Email'] else []
                            consting_vendor = vendor['Vendor_Code'] if vendor['Vendor_Code'] else 0
                            
                            # Encrypt bid_code and vendor_code before adding to the URL
                            encrypted_bid_code = signer.sign(mail_bidCode)
                            encrypted_vendor_code = signer.sign(str(consting_vendor))  # Convert to string before signing

                            vendor_submission_url = f"http://125.22.15.154:9015/bid/vendor_entry/?bid_code={encrypted_bid_code}&vendor_code={encrypted_vendor_code}"

                            html_message = f"""
                            <html>
                                <body style="margin: 0; padding: 15px; background-color: #f4f4f4; font-family: Arial, sans-serif;">
                                    <table align="center" width="100%" style="max-width: 600px; background-color: #ffffff; padding: 25px; border-radius: 6px; box-shadow: 0px 4px 12px rgba(0, 0, 0, 0.1); border-collapse: collapse;">
                                        
                                        <tr>
                                            <td style="font-size: 14px; color: #444; line-height: 1.5; text-align: center;">
                                                <p>Dear Vendor,</p>
                                                <p>Please provide your best possible quotation for the requested items.</p>
                                            </td>
                                        </tr>

                                        <tr>
                                            <td style="text-align: center; padding: 10px;">
                                                <a href="{vendor_submission_url}" 
                                                style="background-color: #004085; color: #ffffff; padding: 8px; text-decoration: none; font-size: 14px; border-radius: 5px; display: inline-block;">
                                                    Submit Quotation
                                                </a>
                                            </td>
                                        </tr>

                                        <tr>
                                            <td style="text-align: center; font-size: 13px; color: #666;">
                                                <p style="margin: 0;">Best Regards,</p>
                                                <p style="font-weight: bold; color: #004085; margin: 5px 0 0;">ISHMAN INTERNATIONAL</p>
                                            </td>
                                        </tr>

                                        <tr>
                                            <td style="text-align: center; font-size: 12px; color: #888; padding: 7px; border-top: 1px solid #ddd;">
                                                <p style="margin: 0;">&copy; 2024 Ishman International. All Rights Reserved.</p>
                                            </td>
                                        </tr>
                                    </table>
                                </body>
                            </html>
                            """
                            try:
                                if recipient_mails_list:  # Ensure emails exist before sending
                                    
                                    # send_mail(
                                    #     subject=subject,
                                    #     message="",  # Plain text version (optional, leave empty if not needed)
                                    #     from_email=settings.EMAIL_HOST_USER,
                                    #     recipient_list= recipient_mails_list,
                                    #     fail_silently=False,
                                    #     html_message=html_message  # Ensure this parameter is used
                                    # )
                                    
                                    email_message = EmailMessage(
                                        subject=subject,
                                        body=html_message,
                                        from_email=settings.EMAIL_HOST_USER,
                                        to=recipient_mails_list,  # No direct recipients, only BCC
                                        bcc=[''],  # Send email as BCC
                                    )
                                    email_message.content_subtype = "html"  # Set content type to HTML
                                    email_message.send(fail_silently=False)
                                                                       
                                    update = """ update Bid_Mail_Status set Mail_Sent_At = %s, Mail_Status = 1, Mail_Count = Mail_Count + 1  
                                                    where Bid_Code = %s and Vendor_Code = %s """
                                    cursor.execute(update,(current_time, mail_bidCode, consting_vendor))
                                    
                                    context = {
                                            "status": "success", 
                                            "message": "Mail sent successfully."
                                    }
                                    
                                    # Return success response
                                    # return JsonResponse({"status": "success", "message": "Mail sent successfully."})
                                
                                else:
                                    
                                    context = {
                                        "status": "error", 
                                        "message": "No recipient emails found."
                                        }
                                
                            except Exception as e:

                                # Return error response
                                return JsonResponse({"status": "error", "message": "Failed to send email.", "error": str(e)})
                            
                        # Management Mail
                        
                        management = """ select Email from MANAGEMENT_MAIL_MT where MENU_CODE = 'MU0109' and active = 1 """
                        cursor.execute(management)
                        management_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        management_mails = [email.strip() for row in management_data if row.get('Email') for email in row['Email'].split(',')]
                        
                        vendor_names = [row['Vendor_Name'] for row in vendor_mails]
                        vendor_count = len(vendor_mails)

                        sql_9 = """ SELECT Item, Expected_Delv_Date, Qty, UOM_Id, U.UOM,C.Cat_Name  FROM BidPostEntry P
                                        join UOM U on P.UOM_Id = U.Id
                                        join Bid_Category C on P.Cat_Code = C.Cat_Code
                                        WHERE Bid_Code = %s """
                        cursor.execute(sql_9, (mail_bidCode,))
                        bid_dtls = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        items = [row['Item'] for row in bid_dtls]
                        Category = [row['Cat_Name'] for row in bid_dtls][0]
                        UOMS = [row['UOM'] for row in bid_dtls]
                        quantities = [row['Qty'] for row in bid_dtls]
                        delv = [row['Expected_Delv_Date'] for row in bid_dtls][0]

                        # Start HTML Table
                        html = """<html>
                                    <body>
                                        <p><strong> Dear Sir, </strong></p>
        
                                        <p>We would like to inform you that a new bid has been successfully generated in the system. Below are the details:</p>
                                        <table border='1' cellpadding='5' cellspacing='0' style='border-collapse: collapse; font-size: 10px;'>
                                            <thead style="background-color: #e5e7eb;">
                                                <tr>
                                                    <th>Vendors</th>
                                                    <th>Items</th>
                                                    <th>Qty</th>
                                                    <th>UOM</th>
                                                    <th>Mail Send Date</th>
                                                    <th>Deadline</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                """

                        # Adding Vendor Names
                        html += "<tr><td style='vertical-align: top;'><ul style='margin: 0; padding-left: 15px; list-style-type: disc;'>"
                        for vendor in vendor_names:
                            html += f"<li style='margin-left: 5px;'>{vendor}</li>"
                        html += "</ul></td>"

                        # Adding Items
                        html += f"<td style='vertical-align: top;' rowspan='{vendor_count}'>"
                        html += "<ul style='margin: 0; padding-left: 15px; list-style-type: disc;'>"
                        for item in items:
                            html += f"<li style='margin-left: 5px;'>{item}</li>"
                        html += "</ul></td>"
                        
                        # Adding Quantity
                        html += f"<td style='vertical-align: top;' rowspan='{vendor_count}'>"
                        html += "<ul style='margin: 0; padding-left: 15px; list-style-type: disc;'>"
                        for qty in quantities:
                            html += f"<li style='margin-left: 5px;'>{qty}</li>"
                        html += "</ul></td>"
                        
                        # Adding UOM
                        html += f"<td style='vertical-align: top;' rowspan='{vendor_count}'>"
                        html += "<ul style='margin: 0; padding-left: 15px; list-style-type: disc;'>"
                        for uom in UOMS:
                            html += f"<li style='margin-left: 5px;'>{uom}</li>"
                        html += "</ul></td>"
                        
                        html+= f"<td style='vertical-align: top; text-align: center;'>{datetime.now().date().strftime('%d-%b-%y')}</td>"
                        
                        html+= f"<td style='vertical-align: top; text-align: center;'>{delv.strftime('%d-%b-%y')}</td>"

                        # Closing the table
                        html += """         </tr>
                                        </tbody>
                                    </table>
                                <p>Please review the bid and take the necessary actions as required. Let us know if you need any further information.</p>
        
                                <p>Best regards,</p>
                            </body></html>
                        """

                        # Sending Email
                        send_mail(
                            subject = f'New Bid Generated for {Category}',
                            message = "",  # Plain text version
                            from_email=settings.EMAIL_HOST_USER,
                            recipient_list = management_mails,
                            fail_silently=False,
                            html_message=html  # Ensure proper formatted HTML is sent
                        )
                            
                        return JsonResponse(context,safe=False)    
                
                elif call == 'selected_mail':
                    
                    mailing_bid = request.GET.get('mailing_bid')     
                    mail_vendor = request.GET.get('mail_vendor')
                    
                    if mailing_bid and mail_vendor:
                        
                            signer = Signer()
                        
                            email = """ select Email from BID_Vendor where Vendor_Code = %s and Email is not null and Email <> '' """
                            cursor.execute(email,(mail_vendor,))
                            vendor_mails_list = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                            vendor_mail = [row['Email'] for row in vendor_mails_list]
                            encrypted_bid_code = signer.sign(mailing_bid)
                            encrypted_vendor_code = signer.sign(str(mail_vendor))  # Convert to string before signing

                            vendor_submission_url = f"http://125.22.15.154:9015/bid/vendor_entry/?bid_code={encrypted_bid_code}&vendor_code={encrypted_vendor_code}"

                            html_message = f"""\ 
                            <html>
                                <body style="margin: 0; padding: 15px; background-color: #f4f4f4; font-family: Arial, sans-serif;">
                                    <table align="center" width="100%" style="max-width: 600px; background-color: #ffffff; padding: 25px; border-radius: 6px; box-shadow: 0px 4px 12px rgba(0, 0, 0, 0.1); border-collapse: collapse;">
                                        
                                        <tr>
                                            <td style="font-size: 14px; color: #444; line-height: 1.5; text-align: center;">
                                                <p>Dear Vendor,</p>
                                                <p>Please provide your best possible quotation for the requested items.</p>
                                            </td>
                                        </tr>

                                        <tr>
                                            <td style="text-align: center; padding: 10px;">
                                                <a href="{vendor_submission_url}" 
                                                style="background-color: #004085; color: #ffffff; padding: 8px; text-decoration: none; font-size: 14px; border-radius: 5px; display: inline-block;">
                                                    Submit Quotation
                                                </a>
                                            </td>
                                        </tr>

                                        <tr>
                                            <td style="text-align: center; font-size: 13px; color: #666;">
                                                <p style="margin: 0;">Best Regards,</p>
                                                <p style="font-weight: bold; color: #004085; margin: 5px 0 0;">ISHMAN INTERNATIONAL</p>
                                               
                                            </td>
                                        </tr>

                                        <tr>
                                            <td style="text-align: center; font-size: 12px; color: #888; padding: 7px; border-top: 1px solid #ddd;">
                                                <p style="margin: 0;">&copy; 2024 Ishman International. All Rights Reserved.</p>
                                            </td>
                                        </tr>
                                    </table>
                                </body>
                            </html>
                            """
                            
                            if vendor_mail:  # Ensure emails exist before sending
                                try:
                                
                                    send_mail(
                                        subject='Second Request: Quotation Required',
                                        message="",  # Plain text version (optional, leave empty if not needed)
                                        from_email=settings.EMAIL_HOST_USER,
                                        recipient_list=vendor_mail,
                                        fail_silently=False,
                                        html_message=html_message  # Ensure this parameter is used
                                    )
                                    
                                    update = """ update Bid_Mail_Status set Mail_Sent_At = %s, Mail_Status = 1, Mail_Count = Mail_Count + 1  where Bid_Code = %s and Vendor_Code = %s """
                                    cursor.execute(update,(current_time, mailing_bid, mail_vendor))
                                    return JsonResponse('Specific Mail sent successfully',safe=False)
                                
                                except:
                                    return JsonResponse('unable to sent the specific mail',safe=False)
                                
                            
                            else:
                                return JsonResponse('Not Any email is bind to the Vendor',safe=False)
                    
                                   
                elif call == 'give_price':
                    BidCode = request.GET.get('BidCode')
                    VendorCode = request.GET.get('VendorCode')
                    
                    if BidCode and VendorCode:
                        check = """ select R.Bid_Code, R.Row_Id, P.Item, R.Vendor_Rate, R.Vendor_Code from BidPostEntry P
                                        join Bid_Vendor_Rate R on P.Bid_Code = R.Bid_Code and P.Row_Id = R.Row_Id
                                        where P.Bid_Code = %s and R.Vendor_Code = %s and R.Quoted_Rate is null """
                                    
                        cursor.execute(check,(BidCode,VendorCode))
                        reee = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]

                        return JsonResponse(reee,safe=False)
                    
                    else:
                        return JsonResponse([],safe=False)
                    
                # elif call == 'ishman_price':
                #     price_rows = request.GET.get('pricerows')

                #     if price_rows:
                #         price_rows = int(price_rows)
                #         is_updated = False
                        
                #         for i in range(price_rows):
                #             bid_code = request.GET.get(f'bid_code_{i}')
                #             row_id = request.GET.get(f'row_Id_{i}')
                #             vendor_code = request.GET.get(f'vendor_code_{i}')
                #             ishman_price = request.GET.get(f'ishman_price_{i}')
                            
                #             print(f"Row {i}: Bid Code = {bid_code}, Row ID = {row_id}, Vendor Code = {vendor_code}, Ishman Price = {ishman_price}")
                            
                #             if bid_code and row_id and vendor_code and ishman_price:
                #                 check = """ select * from Bid_Vendor_Rate where Bid_Code = %s and Row_Id = %s and Vendor_Code = %s 
                #                                 and Quoted_Rate is null and Revised_vendor_Rate is null """
                #                 cursor.execute(check,(bid_code, row_id, vendor_code))
                #                 is_revised = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                                
                #                 if is_revised:
                #                     update = """ update Bid_Vendor_Rate set Quoted_Rate = %s where Bid_Code = %s and Row_Id = %s and Vendor_Code = %s  """
                #                     cursor.execute(update,(ishman_price, bid_code, row_id, vendor_code))
                #                     is_updated = True

                #                     fetch = """ select Bid_Code,Row_Id, Vendor_Code, Vendor_Rate, Quoted_Rate from Bid_Vendor_Rate 
                #                                     where Bid_Code = %s and Vendor_Code = %s order by Vendor_Rate  """
                                    
                #                     cursor.execute(fetch,(bid_code, vendor_code))
                #                     updated_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                                
                #                 else:
                #                     is_updated = False

                #         if is_updated:
                #             context = {
                #                 'Status': 1,
                #                 'Msg': 'Ishman Price has been Submitted',
                #                 'updated_data': updated_data,
                #             }
                                    
                #             return JsonResponse(context,safe=False)
                        
                #         else: 
                #             context = {
                #                 'Status': 0,
                #                 'Msg': 'Alert! Ishman Price is already Exists',
                #                 'updated_data': None
                #             }
                            
                #             return JsonResponse(context,safe=False)
    
                elif call == 'ishman_price':
                    price_rows = request.GET.get('pricerows')

                    if price_rows:
                        price_rows = int(price_rows)
                        is_updated = False
                        
                        for i in range(price_rows):
                            bid_code = request.GET.get(f'bid_code_{i}')
                            row_id = request.GET.get(f'row_Id_{i}')
                            vendor_code = request.GET.get(f'vendor_code_{i}')
                            ishman_price = request.GET.get(f'ishman_price_{i}')
                            
                            print(f"Row {i}: Bid Code = {bid_code}, Row ID = {row_id}, Vendor Code = {vendor_code}, Ishman Price = {ishman_price}")
                            
                            if bid_code and row_id and vendor_code and ishman_price:
                                check = """ select * from Bid_Vendor_Rate where Bid_Code = %s and Row_Id = %s and Vendor_Code = %s 
                                                and Quoted_Rate is null and Revised_vendor_Rate is null """
                                cursor.execute(check,(bid_code, row_id, vendor_code))
                                is_revised = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                                
                                if is_revised:
                                    update = """ update Bid_Vendor_Rate set Quoted_Rate = %s where Bid_Code = %s and Row_Id = %s and Vendor_Code = %s  """
                                    cursor.execute(update,(ishman_price, bid_code, row_id, vendor_code))
                                    is_updated = True

                                    fetch = """ select Bid_Code,Row_Id, Vendor_Code, Vendor_Rate, Quoted_Rate from Bid_Vendor_Rate 
                                                    where Bid_Code = %s and Vendor_Code = %s order by Vendor_Rate  """
                                    
                                    cursor.execute(fetch,(bid_code, vendor_code))
                                    updated_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                                
                                else:
                                    is_updated = False

                        if is_updated:
                            context = {
                                'Status': 1,
                                'Msg': 'Ishman Price has been Submitted',
                                'updated_data': updated_data,
                            }
                                    
                            return JsonResponse(context,safe=False)
                        
                        else: 
                            context = {
                                'Status': 0,
                                'Msg': 'Alert! Ishman Price is already Exists',
                                'updated_data': None
                            }
                            
                            return JsonResponse(context,safe=False)
                
            cursor.close()

        special_rights_arr = [permission["Perm_Code"] for permission in special_rights]

        dtl_indices = list(range(19))
        # rate_indices = list(range(16))
        # ranking_indices = list(range(16))
        
        # Rate Seach Indices
        base_index = 17
        
        if 'Perm0316' in special_rights_arr:
            base_index += 3
        if 'Perm0317' in special_rights_arr:
            base_index += 1

        rate_indices = list(range(base_index))
        
        # Ranking Search Indices  
        base_ranking_indices = 15
        
        if 'Perm0316' in special_rights_arr:
            base_ranking_indices += 3
            
        if 'Perm0317' in special_rights_arr:
            base_ranking_indices += 1

        ranking_indices = list(range(base_ranking_indices))
            
                   
        context = {
            "base_rights" : request.base_rights,
            "details_report": result,
            "dtl_indices": dtl_indices,
            "rate_indices": rate_indices,
            "ranking_indices": ranking_indices,
            "from_date": from_date,
            "to_date": to_date,
            "bid_type": dropdown_bidtype,
            'special_rights': special_rights_arr,
            'special_rights_arr': json.dumps(special_rights_arr),
        }
        
        return render(request,'bid_report.html',context)
    
    def post(self,request):
        
        return redirect('BidReportPage')