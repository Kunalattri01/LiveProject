from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.http import JsonResponse
from datetime import datetime
from django.contrib import messages
from django.core.files.storage import FileSystemStorage
from django.conf import settings
from django.utils.dateparse import parse_datetime
import os
import re
# from django.core.mail import send_mail
# from django.core.signing import Signer

class BidTrimsView(View):
    def get(self,request):
        
        userid = request.session.get('userid')
            
        with connection.cursor() as cursor:
            
            sql = """ select B.Id ,B.Bid_Type
                        from GlobalPermissions G
                        join PermissionList P on G.Menu_Code = P.Menu_Code and G.Perm_Code = P.Perm_Code
                        join BID_Type B on P.Perm_Name = B.BID_Type
                        where G.Perm_Type = 'Other' and G.Menu_Code ='MU0101' and G.User_Id = %s and G.Deleted = 0 """
            cursor.execute(sql,(userid,))
            dropdown_bidtype = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            if call:= request.GET.get('call'):
                if call == 'get_table':
                    bid_type = request.GET.get('bid_type')
                    
                    if bid_type:
                        sql = """ select BID_Type, Seq_No, Header_Name, Field_Type, Field_Value, Is_Mandatory from Bid_Header where Bid_Type = %s and Active = 1 order by Seq_No """
                        cursor.execute(sql,(bid_type,))
                        table = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                        
                        result = []
                        for row in table:
                            is_exists = False
                            
                            if row['Field_Type'] == 'dropdown' and (row['Header_Name'] == 'Item Category' or row['Header_Name'] == 'Buyer' or row['Header_Name'] == 'UOM' or row['Header_Name'] == 'Item Sub Category' or row['Header_Name'] == 'Local-Imp'):
                                is_exists = True
                                
                                FieldType = row['Header_Name']
                                
                                cursor.execute(""" EXEC BindBidDropdown 
                                                    @Bid_Type = %s,
                                                    @FieldType = %s """, [bid_type,FieldType])
                                options = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]

                                
                                result.append({
                                    'BID_Type': row['BID_Type'],
                                    'Seq_No': row['Seq_No'],
                                    'Header_Name': row['Header_Name'],
                                    'Field_Type': row['Field_Type'],
                                    'Is_Mandatory': row['Is_Mandatory'],
                                    'Field_Value': options,
                                })
                                
                            if not is_exists:
                                result.append({
                                    'BID_Type': row['BID_Type'],
                                    'Seq_No': row['Seq_No'],
                                    'Header_Name': row['Header_Name'],
                                    'Field_Type': row['Field_Type'],
                                    'Is_Mandatory': row['Is_Mandatory'],
                                    'Field_Value': None,
                                })

                        return JsonResponse(result,safe=False)
                    
                    else:
                        return JsonResponse([],safe=False)

        context = {
            'base_rights': request.base_rights,
            'main_buttons': True,
            'dropdown_bidtype': dropdown_bidtype,
        }
        return render(request,'bid_entry.html',context)
    
    def post(self,request):
        
        # Define the upload folder
        UPLOAD_FOLDER = os.path.join('assets', 'static', 'media', 'BID', 'Trims')

        # Create FileSystemStorage object
        fs = FileSystemStorage(location=os.path.join(settings.BASE_DIR, UPLOAD_FOLDER))
        
        counter = int(request.POST.get('counter'))
        bid_type = request.POST.get('bid_type')
        expected_delv = request.POST.get('expected_delv')
        bid_deadline = parse_datetime(request.POST.get('bid_deadline'))
        
        if bid_type and expected_delv and bid_deadline:
            
            with connection.cursor() as cursor:
                # Fetch max Bid_Code    
                id_fetch = """ SELECT ISNULL(MAX(CAST(SUBSTRING(Bid_Code, LEN(Bid_Code) - CHARINDEX('/', REVERSE(Bid_Code)) + 2, 
                    LEN(Bid_Code)) AS INT)), 0) + 1 AS Max_Value FROM BidPostEntry """

                cursor.execute(id_fetch)
                id_tuple = cursor.fetchone()  # Use fetchone to get the result
                id_value = id_tuple[0]  # Extracts the first element of the tuple
                
                formattedDate = datetime.now().strftime('%d%m%y')
                bid_code = f"BID/{formattedDate}/{id_value}"
        
                for i in range(counter + 1):
                
                    brand = request.POST.get(f'brand_{i}')
                    buyer = request.POST.get(f'buyer_{i}')
                    color = request.POST.get(f'color_{i}')
                    image = request.FILES.get(f'image_{i}')
                    item = request.POST.get(f'item_{i}')
                    item_category = request.POST.get(f'item_category_{i}')
                    item_sub_category = request.POST.get(f'item_sub_category_{i}')
                    location = request.POST.get(f'location_{i}')
                    order_no = request.POST.get(f'order_no_{i}')
                    org_sample_buyer = request.POST.get(f'original_sample_buyer_{i}')
                    qty = request.POST.get(f'qty_{i}')
                    quality = request.POST.get(f'quality_{i}')
                    remarks = request.POST.get(f'remarks_{i}')
                    size = request.POST.get(f'size_{i}')
                    style_no = request.POST.get(f'style_no_{i}')
                    uom = request.POST.get(f'uom_{i}')
                    
                    entry_by = request.session.get('userid')
                    entry_on = datetime.now()
                    
                    # row_id = i
                    sql = """ select Row_Id from BidPostEntry order by Row_Id desc """
                    cursor.execute(sql)
                    id_tuple = cursor.fetchone()
                    
                    if id_tuple:
                        row_id = id_tuple[0] +  1
                    else:
                        row_id = 1 
                               
                    # Rename and save the image
                    img_path = None
                    if image:
                        ext = os.path.splitext(image.name)[1]  # Extract file extension (.jpg, .png, etc.)

                        # Remove special characters and replace spaces with underscores
                        safe_item = re.sub(r'[^a-zA-Z0-9_]', '_', item.strip())  

                        # Format: BID_150325_8_Lace_Pink.jpg
                        safe_filename = bid_code.replace("/", "_") + f"_{safe_item}{ext}"  

                        # Save the file with the cleaned filename
                        saved_path = fs.save(safe_filename, image)  
                        img_path = fs.url(saved_path)  # Get relative URL
                                            
                    insert = """ 
                        INSERT INTO BidPostEntry 
                        (BID_Type , Expected_Delv_Date,bid_sub_deadline, Bid_Code, Buyer_Code, Org_Sample_Buyer, Style_No, Order_No, Cat_Code, Sub_Cat_Code, Item, Brand, 
                        Quality, Qty, UOM_Id, Color, Size, Remark, Location, Image, Entry_by, Entry_On, Row_Id) 
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) 
                    """

                    values = (
                        bid_type, expected_delv, bid_deadline, bid_code, buyer, org_sample_buyer, style_no, order_no, item_category, item_sub_category, item, brand,
                        quality, qty, uom, color, size, remarks, location, img_path, entry_by, entry_on, row_id
                    )

                    cursor.execute(insert, values)
                    
                    
                vend = """ select Vendor_Code from BID_Vendor where Category = %s and active = 1 """
                cursor.execute(vend,(item_category,))
                vendor_mails = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                for i, mail in enumerate(vendor_mails):
                    
                    insert = """ insert into Bid_Mail_Status(Bid_Code,Vendor_Code) Values(%s,%s) """
                    cursor.execute(insert,(bid_code,mail['Vendor_Code']))
                    
                    print(i, mail['Vendor_Code'])
                
                # email = """ select Email,Vendor_Code from BID_Vendor where Category = %s """
                # cursor.execute(email,(item_category,))
                # vendor_mails = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                # subject = "Request for Quotation: Vendor Pricing Inquiry"
                
                # signer = Signer()
                
                # for vendor in vendor_mails:
                #     recipient_mails_list = [email.strip() for email in vendor['Email'].split(',')] if vendor['Email'] else []
                #     consting_vendor = vendor['Vendor_Code'] if vendor['Vendor_Code'] else 0

                #     # Encrypt bid_code and vendor_code before adding to the URL
                #     encrypted_bid_code = signer.sign(bid_code)
                #     encrypted_vendor_code = signer.sign(str(consting_vendor))  # Convert to string before signing

                #     vendor_submission_url = f"http://125.22.15.154:9015/bid/vendor_entry/?bid_code={encrypted_bid_code}&vendor_code={encrypted_vendor_code}"

                #     html_message = f"""\ 
                #     <html>
                #         <body style="margin: 0; padding: 15px; background-color: #f4f4f4; font-family: Arial, sans-serif;">
                #             <table align="center" width="100%" style="max-width: 600px; background-color: #ffffff; padding: 25px; border-radius: 6px; box-shadow: 0px 4px 12px rgba(0, 0, 0, 0.1); border-collapse: collapse;">
                                
                #                 <tr>
                #                     <td style="font-size: 14px; color: #444; line-height: 1.5; text-align: center;">
                #                         <p>Dear Vendor,</p>
                #                         <p>Please provide your best possible quotation for the requested items.</p>
                #                     </td>
                #                 </tr>

                #                 <tr>
                #                     <td style="text-align: center; padding: 10px;">
                #                         <a href="{vendor_submission_url}" 
                #                         style="background-color: #004085; color: #ffffff; padding: 8px; text-decoration: none; font-size: 14px; border-radius: 5px; display: inline-block;">
                #                             Submit Quotation
                #                         </a>
                #                     </td>
                #                 </tr>

                #                 <tr>
                #                     <td style="text-align: center; font-size: 13px; color: #666;">
                #                         <p style="margin: 0;">Best Regards,</p>
                #                         <p style="font-weight: bold; color: #004085; margin: 5px 0 0;">ISHMAN INTERNATIONAL</p>
                #                         <p style="margin: 2px 0;"><a href="mailto:raising@ishman.com" style="color: #004085; text-decoration: none;">raising@ishman.com</a></p>
                #                         <p style="margin: 0;">Phone: +91-XXXXXXXXXX</p>
                #                     </td>
                #                 </tr>

                #                 <tr>
                #                     <td style="text-align: center; font-size: 12px; color: #888; padding: 7px; border-top: 1px solid #ddd;">
                #                         <p style="margin: 0;">&copy; 2024 Ishman International. All Rights Reserved.</p>
                #                     </td>
                #                 </tr>
                #             </table>
                #         </body>
                #     </html>
                #     """

                #     if recipient_mails_list:  # Ensure emails exist before sending
                #         send_mail(
                #             subject=subject,
                #             message="",  # Plain text version (optional, leave empty if not needed)
                #             from_email=settings.EMAIL_HOST_USER,
                #             recipient_list=recipient_mails_list,
                #             fail_silently=False,
                #             html_message=html_message  # Ensure this parameter is used
                #         )

            messages.success(request, 'Bid Has Rised Successfully')
            
        return redirect('BidTrimsPage')