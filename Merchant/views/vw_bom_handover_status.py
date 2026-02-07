from django.views import View
from django.shortcuts import render, redirect
from django.db import connections, connection
from datetime import datetime
from Database.models import *
import datetime
from django.http import JsonResponse
from django.contrib import messages
from django.conf import settings
from django.core.mail import send_mail
from django.core.mail import EmailMessage
from itertools import zip_longest
######################################################################################################
################################################################################################
############### IMPORTANT: Remember to DATA_UPLOAD_MAX_NUMBER_FIELDS = 10000 #####################
##################################################################################################
#######################################################################################################

class BomHandoverView (View):
    def get(self, request):
        
        rights_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code__app_buyer_code")
        rights_buyer = tuple([row['buyer_code__app_buyer_code'] for row in rights_buyer])
        rights_buyer_str = ",".join([f"'{buyer}'" for buyer in rights_buyer])
        print('rights_buyer',rights_buyer_str)
        
        
        dropdown_buyers = []
        data = []

        with connections["ORACLE"].cursor() as cursor:
            
            today = datetime.datetime.today()
        
            if today.month < 4:
                start_year = today.year - 1
            else:
                start_year = today.year

            from_date = request.GET.get('from_date') or datetime.datetime(start_year, 4, 1).date()
            to_date = request.GET.get('to_date') or datetime.datetime.now().date()
            
            # from_date = request.GET.get("from_date") or  datetime.datetime.now().date()
            # to_date = request.GET.get("to_date") or datetime.datetime.now().date()
            buyer = request.GET.get("buyer") or ''
            status = request.GET.get("status") or ''
            
            # ======================= [ Dropdown Query ] ===============================================================
            
            # sql_buyer= f""" SELECT DISTINCT BUYER_NAME, BUYER_CODE FROM BUYER_MT where buyer_name <>'DUMMY' ORDER BY  BUYER_NAME """
            sql_buyer= f""" SELECT DISTINCT BUYER_NAME, TRIM(BUYER_CODE) AS BUYER_CODE FROM BUYER_MT where buyer_name <>'DUMMY' AND TRIM(BUYER_CODE) IN ({rights_buyer_str}) ORDER BY  BUYER_NAME """
            
            cursor.execute(sql_buyer)
            dropdown_buyers = [
                {cursor.description[i][0]: value for i, value in enumerate(row)}
                for row in cursor.fetchall()
            ]
            
            # ========================== [ Main Query ] =========================================================
            
            sql = f""" select trim(B.BUYER_CODE) as BUYER_CODE, B.BUYER_NAME, S.STYLE_NO,S.ORDER_NO,S.ORDER_DATE AS BOM_ENTRY_DATE, OM.MERCHANDISER
                        from order_st_mt S 
                        JOIN ORDER_MT OM ON S.ORDER_NO=OM.ORDER_NO
                        JOIN BUYER_MT B ON S.BUYER_CODE=B.BUYER_CODE
                        ---where (S.buyer_code='{buyer}' OR '{buyer}' IS NULL)
                        where ('{buyer}' IS NOT NULL AND TRIM(S.BUYER_CODE) = '{buyer}' OR '{buyer}' IS NULL AND TRIM(S.BUYER_CODE) IN ({rights_buyer_str}))
                        AND S.ORDER_DATE>= '{from_date}'
                        AND S.ORDER_DATE<= '{to_date}'  
                        AND S.SHIPPED_STATUS='I' AND S.CANCEL_DATE IS NULL
                        ORDER BY TO_NUMBER(REGEXP_SUBSTR(S.ORDER_NO, '[0-9]+$', 1, 1)),S.ORDER_NO """
                
            cursor.execute(sql)
            data = [
                {cursor.description[i][0]: value for i, value in enumerate(row)}
                for row in cursor.fetchall()
            ]
            
                       
            search_indices = list(range(12))
            cursor.close()

            
        with connection.cursor() as cursor: 
            
            merchant_buyer = request.GET.get("merchant_buyer", "")
            merchant_style = request.GET.get("merchant_style", "")
            merchant_order = request.GET.get("merchant_order", "")
            
            
            # ===========================================
            
            logged_emp = request.session.get('userid')
            login_desg = f"""select dsg.Desg_Name from EmployeeDetails as emp
                            join Designation as dsg on emp.Employee_Designation = dsg.Desg_Code
                            where emp.EmpCode = '{logged_emp}' """
            cursor.execute(login_desg)
            logged_Designation = [
                    {cursor.description[i][0]: (value.date() if isinstance(value, datetime.datetime) else value) for i, value in enumerate(row)}
                    for row in cursor.fetchall()
                ]
            logged_Designation = [row['Desg_Name'] for row in logged_Designation]
            # print('logged_Designation',logged_Designation)  
            
            # ==================================
            sql_bom_handover = f"""SELECT id, buyer_code, style_no, order_no, bom_submitted, bom_submit_date, bom_received, bom_receive_date FROM bomhandover"""
            cursor.execute(sql_bom_handover)
            bom_handover = [
                    {cursor.description[i][0]: (value.date() if isinstance(value, datetime.datetime) else value) for i, value in enumerate(row)}
                    for row in cursor.fetchall()
                ]
                        
            for record in data:
                match_found = False  # Initialize a flag for each record
                for bom in bom_handover:
                    if (record['BUYER_CODE'] == bom['buyer_code'] and 
                        record['STYLE_NO'] == bom['style_no'] and 
                        record['ORDER_NO'] == bom['order_no']):
                        # Update the record if a match is found
                        record['bom_submitted'] = bom['bom_submitted']
                        record['bom_submit_date'] = bom['bom_submit_date']
                        record['bom_received'] = bom['bom_received']
                        record['bom_receive_date'] = bom['bom_receive_date']
                        match_found = True  # Mark that a match was found
                        break  # No need to check further, exit the loop
    
                if not match_found:
                    # If no match was found, assign default values
                    record['bom_submitted'] = False
                    record['bom_submit_date'] = None
                    record['bom_received'] = False
                    record['bom_receive_date'] = None
            
            match status:
                case "All":
                    pass
                case "Pending": 
                    data = [item for item in data if (item['bom_submitted'] == False and item['bom_received'] == False)] 
                case "Handover":
                    data = [item for item in data if (item['bom_submitted'] == True and item['bom_received'] == False or item['bom_received'] == None)]      
                case "Handover_received":
                    data = [item for item in data if (item['bom_submitted'] == True and item['bom_received'] == True)]
                    
            # ================================ [Show comments in table query] =====================================================
            if merchant_buyer and merchant_style and merchant_order:

                sql_handover_id = f"""SELECT id FROM bomhandover where buyer_code='{merchant_buyer}' AND style_no='{merchant_style}' AND order_no='{merchant_order}'"""

                cursor.execute(sql_handover_id)
                result = cursor.fetchone()
                if result:
                    handover_id = result[0]
                else:
                    handover_id = 0
                
                # ================================== [ Show Merchant Comments ] ========================================                
                sql_merchantComment = f"""SELECT comment_id, merchant_date, merchant_comments, username from bom_handover_comment"""
                cursor.execute(sql_merchantComment)
                merchant_comment = [
                    {cursor.description[i][0]: (value.date().strftime('%d-%m-%Y') if isinstance(value, datetime.datetime) else value) for i, value in enumerate(row)}
                    for row in cursor.fetchall()
                ]
                
                 # ================================== [ Show Store Comments ] ========================================                
                sql_storeComment = f"""SELECT comment_id, store_date, store_comments, username from bom_handover_comment"""
                cursor.execute(sql_storeComment)
                store_comment = [
                    {cursor.description[i][0]: (value.date().strftime('%d-%m-%Y') if isinstance(value, datetime.datetime) else value) for i, value in enumerate(row)}
                    for row in cursor.fetchall()
                ]
                cursor.close()

                return JsonResponse({"merchant_comment": merchant_comment, "store_comment": store_comment, "handover_id": handover_id})
        
                
            
            # Convert datetime to string in data object
            for item in data:
                if isinstance(item.get('BOM_ENTRY_DATE'), datetime.datetime):
                    item['BOM_ENTRY_DATE'] = item['BOM_ENTRY_DATE'].strftime('%d-%m-%Y')
              
            context = {
                # "main_buttons": True,
                "from_date": from_date,
                "to_date": to_date,
                "buyer": buyer,
                "status": status,
                "logged_Designation": logged_Designation,
                "dropdown_buyers": dropdown_buyers,
                "search_indices": search_indices,
                "data": data,
            }   
            
            # context = {
            #     "warn_mail": warn_mail,
            #     "grouped_warn_mail": grouped_warn_mail,
            # }  

        
        return render(request, "bom_handover_status.html", context)
       
    
    def post(self, request):
        today = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # Bomhandover input
        submitCheckbox = request.POST.get("submit-checkboxes")
        submitBuyer = request.POST.get('submit-buyers') or ''
        submitStyle = request.POST.get('submit-styles') or ''
        submitOrder = request.POST.get('submit-orders') or ''
        submitEntryDate = datetime.datetime.strptime(request.POST.get('submit-entry-dates', ''), "%d-%m-%Y").strftime("%Y-%m-%d") if request.POST.get('submit-entry-dates') else None
        submitComment = request.POST.get("submit-comment") or ''
        merchandiser = request.POST.get('merchandiser') or ''
        
        receive_checkboxes = request.POST.get("receive-checkboxes")
        receive_buyers = request.POST.get('receive-buyers') or ''
        receive_styles = request.POST.get('receive-styles') or ''
        receive_orders = request.POST.get('receive-orders') or ''
        receive_comment = request.POST.get('receive-comment') or ''
        
        receive_checkboxes_list = receive_checkboxes.split(',')
        receive_buyers_list = receive_buyers.split(',')
        receive_styles_list = receive_styles.split(',')
        receive_orders_list = receive_orders.split(',')
        receive_comments_list = receive_comment.split(',')
        
        # print("submitCheckbox: ", submitCheckbox)
        # print("submitBuyer: ", submitBuyer)
        # print("submitStyle: ", submitStyle)
        # print("submitOrder: ", submitOrder)
        # print("submitEntryDate: ", submitEntryDate)
        # print("submitComment: ", submitComment)
        # print("receiveCheckbox: ", receiveCheckbox)
        # print("receiveBuyer: ", receiveBuyer)
        # print("receiveStyle: ", receiveStyle)
        # print("receiveComment: ", receiveComment)
        
        # print("receive_checkboxes_list: ", receive_checkboxes_list)
        # print("receive_buyers_list: ", receive_buyers_list)
        # print("receive_styles_list: ", receive_styles_list)
        # print("receive_orders_list: ", receive_orders_list)
        # print("receive_comments_list: ", receive_comments_list)

        with connection.cursor() as cursor:
            # data = request.session.get('data', [])
            # User ID and EmpCode lookup
            userID = request.session.get('userid')
            sql_empcode = f"SELECT EmpCode FROM EmployeeDetails WHERE EmpCode='{userID}'"
            cursor.execute(sql_empcode)
            EmpCode = cursor.fetchone()
            
            if EmpCode:
                EmpCode = EmpCode[0]
            else:
                EmpCode = None
                
                      # ============== Fetching Employee Name ==============
            sql_empname = f""" SELECT 
                            CASE 
                                WHEN CHARINDEX(' ', EmpName) > 0 THEN LEFT(EmpName, CHARINDEX(' ', EmpName) - 1)
                                ELSE EmpName
                            END AS EmpName
                            FROM EmployeeDetails WHERE EmpCode='{userID}' """
            cursor.execute(sql_empname)
            EmpName = cursor.fetchone()
            
            if EmpName:
                EmpName = EmpName[0]
            else:
                EmpName = None
            
                
        
            # for i in data:  
            #     i['BOM_ENTRY_DATE'] = datetime.datetime.strptime(i['BOM_ENTRY_DATE'], "%d-%m-%Y").strftime('%Y-%m-%d')    

            #     sql_allData = f"""INSERT INTO bomhandover(buyer_code, style_no, order_no, bom_entry_date, merchandiser) VALUES ('{i['BUYER_CODE']}', '{i['STYLE_NO']}', '{i['ORDER_NO']}', '{i['BOM_ENTRY_DATE']}', '{i['MERCHANDISER']}')"""
                
            #     cursor.execute(sql_allData)


            # Run the "submit" logic only once
            if bool(submitCheckbox):
                
                sql_merchant_id = f"""SELECT id FROM bomhandover WHERE buyer_code='{submitBuyer}' AND style_no='{submitStyle}' AND order_no='{submitOrder}'"""
                cursor.execute(sql_merchant_id)
                # print("3")
                merchantResult = cursor.fetchone()
                merchantId = merchantResult[0] if merchantResult else None
                
                if merchantId: 
                    sql_update_handover = f""" UPDATE bomhandover SET bom_submitted='{submitCheckbox}', bom_submit_date='{today}', handover_by='{EmpCode}' WHERE buyer_code='{submitBuyer}' AND style_no='{submitStyle}' AND order_no='{submitOrder}' """
                    cursor.execute(sql_update_handover)
                
                else:
                    sql_insert_handover = f"""INSERT INTO bomhandover(buyer_code, style_no, order_no, bom_entry_date, bom_submitted, bom_submit_date, handover_by, merchandiser) VALUES ('{submitBuyer}', '{submitStyle}', '{submitOrder}', '{submitEntryDate}', '{submitCheckbox}', '{today}', '{EmpCode}', '{merchandiser}')"""
                    cursor.execute(sql_insert_handover)
                
                # print("1")

                # Save "submit" comment if exists
                if submitComment:
                    sql_merchant_id = f"""SELECT id FROM bomhandover WHERE buyer_code='{submitBuyer}' AND style_no='{submitStyle}' AND order_no='{submitOrder}'"""
                    cursor.execute(sql_merchant_id)
                    merchantResult = cursor.fetchone()
                    merchantID = merchantResult[0] if merchantResult else 0
                    
                    sql_merchant_comment = f"""INSERT INTO bom_handover_comment(comment_id, merchant_date, merchant_comments, buyer_code_id, username) 
                                            VALUES ('{merchantID}', '{today}', '{submitComment}', '{submitBuyer}', '{EmpName}')"""
                    cursor.execute(sql_merchant_comment)
                    # print("2")

            # Run the "receive" logic in a loop
            for receiveCheckbox, receiveBuyer, receiveStyle, receiveOrder, receiveComment in zip_longest(
                    receive_checkboxes_list, receive_buyers_list, receive_styles_list, receive_orders_list, receive_comments_list, fillvalue=None):

                if bool(receiveCheckbox):
                    # Update the existing handover record
                    sql_store_id = f"""SELECT id FROM bomhandover WHERE buyer_code='{receiveBuyer}' AND style_no='{receiveStyle}' AND order_no='{receiveOrder}'"""
                    cursor.execute(sql_store_id)
                    # print("3")
                    storeResult = cursor.fetchone()
                    storeID = storeResult[0] if storeResult else 0

                    if storeID:
                        sql_receive_data = f"""UPDATE bomhandover 
                                            SET bom_received='{receiveCheckbox}', bom_receive_date='{today}', receive_by='{EmpCode}' 
                                            WHERE id={storeID}"""
                        cursor.execute(sql_receive_data)
                        # print("4")

                    # Save "receive" comment if exists
                    if receiveComment:
                        sql_store_comment = f"""INSERT INTO bom_handover_comment(comment_id, store_date, store_comments, buyer_code_id, username) 
                                                VALUES ('{storeID}', '{today}', '{receiveComment}', '{receiveBuyer}', '{EmpName}')"""
                        cursor.execute(sql_store_comment)
                        # print("5")
            
            if request.POST.get('send-button') == 'send':
                subject = request.POST.get('subject')
                mailBody = request.POST.get('mail-body') or ''
                to_list = [email.strip() for email in request.POST.get('to', '').split(',')]
                cc_list = [email.strip() for email in request.POST.get('cc', '').split(',')]
                bcc_list = [email.strip() for email in request.POST.get('bcc', '').split(',')]
                files = request.FILES.getlist('pdf_files')  # xGet the uploaded files
                
                try:
                    # Create an EmailMessage object
                    email = EmailMessage(subject, mailBody, None, to_list)

                    # Add CC and BCC recipients
                    email.cc = cc_list
                    email.bcc = bcc_list
                    
                    # Attach the files
                    for file in files:
                        if file.content_type == 'application/pdf' and file.size <= 2 * 1024 * 1024:  # Validate file type and size
                            email.attach(file.name, file.read(), file.content_type)
                        else:
                            messages.error(request, f"File '{file.name}' is not a valid PDF or exceeds 2 MB.")
                            return render(request, 'your_template.html')

                    # Send the email
                    email.send()

                    # Display success message
                    messages.success(request, 'Mail sent successfully!')

                except Exception as e:
                    # Display error message
                    messages.error(request, 'Mail not sent. Please try again.')
                    print(f"Error: {e}")  
            
            cursor.close()
        
        return redirect(request.get_full_path())
    
    
    
    # def post(self, request):
    #     today = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
    #     # Bomhandover input
    #     submitCheckbox = request.POST.get("submit-checkboxes")
    #     submitBuyer = request.POST.get('submit-buyers') or ''
    #     submitStyle = request.POST.get('submit-styles') or ''
    #     submitOrder = request.POST.get('submit-orders') or ''
    #     submitEntryDate = datetime.datetime.strptime(request.POST.get('submit-entry-dates', ''), "%d-%m-%Y").strftime("%Y-%m-%d") if request.POST.get('submit-entry-dates') else None
    #     submit_comment = request.POST.get("submit-comment") or ''
    #     submit_comments_list = submit_comment.split(',')
    #     receiveCheckbox = request.POST.get("receive-checkboxes")
    #     receiveBuyer = request.POST.get('receive-buyers') or ''
    #     receiveStyle = request.POST.get('receive-styles') or ''
    #     receiveOrder = request.POST.get('receive-orders') or ''
    #     receive_comment = request.POST.get('receive-comment') or ''
    #     receive_comments_list = receive_comment.split(',')
        
    #     # print("submitEntryDate: ", submitEntryDate)

    #     with connection.cursor() as cursor:
            
    #         # handover_by = Employee.objects.get(empcode = request.session.get('userid'))
    #         # receive_by = Employee.objects.get(empcode = request.session.get('userid'))
            
    #         userID = request.session.get('userid')
            
    #         sql_empcode = f"""SELECT EmpCode from EmployeeDetails where EmpCode='{userID}'"""
    #         cursor.execute(sql_empcode)
    #         EmpCode = cursor.fetchone()
            
    #         if bool(submitCheckbox) and not bool(receiveCheckbox):
    #             # ======================== [ Save data in bomhandover table] ====================================
    #             sql_handover = f"""INSERT INTO bomhandover(buyer_code, style_no, order_no, bom_entry_date, bom_submitted, bom_submit_date, handover_by) VALUES ('{submitBuyer}', '{submitStyle}', '{submitOrder}', '{submitEntryDate}', '{submitCheckbox}', '{today}', '{EmpCode[0]}')"""
               
    #             cursor.execute(sql_handover)
           
            
                
    #         if bool(submitCheckbox) and bool(receiveCheckbox):
    #             sql_handover_data = f"""INSERT INTO bomhandover(buyer_code, style_no, order_no, bom_entry_date, bom_submitted, bom_submit_date, handover_by, bom_received, bom_receive_date, receive_by) VALUES ('{submitBuyer}', '{submitStyle}', '{submitOrder}', '{submitEntryDate}', '{submitCheckbox}', '{today}', '{EmpCode[0]}' , '{receiveCheckbox}', '{today}', '{EmpCode[0]}')"""
                
    #             cursor.execute(sql_handover_data)
               
                
    #         # ======================================= [ Get Bomhandover ID ] ===========================================
    #         sql_merchant_id = f"""SELECT id FROM bomhandover where buyer_code='{submitBuyer}' AND style_no='{submitStyle}' AND order_no='{submitOrder}'"""

    #         cursor.execute(sql_merchant_id)
    #         merchantResult = cursor.fetchone()
    #         if merchantResult:
    #             merchantID = merchantResult[0]
    #         else:
    #             merchantID = 0
            
    #         sql_store_id = f"""SELECT id FROM bomhandover where buyer_code='{receiveBuyer}' AND style_no='{receiveStyle}' AND order_no='{receiveOrder}'"""

    #         cursor.execute(sql_store_id)
    #         storeResult = cursor.fetchone()
    #         if storeResult:
    #             storeID = storeResult[0]
    #         else:
    #             storeID = 0
            
    #         if not bool(submitCheckbox) and bool(receiveCheckbox):
    #             # =================================== [ Save store data in bomhandover ] ========================================
    #             sql_receive_data = f"""UPDATE bomhandover SET bom_received='{receiveCheckbox}', bom_receive_date='{today}', receive_by='{EmpCode[0]}' WHERE id={storeResult[0]}
    #             """
    #             cursor.execute(sql_receive_data)
              
            
    #         for submitComment in submit_comments_list:
    #             if submitComment:
    #                 # ====================== [ Save data in merchant comment table query ] ======================================
    #                 sql_merchant_comment = f"""INSERT INTO bom_handover_comment(comment_id, merchant_date, merchant_comments, buyer_code_id) VALUES ('{merchantID}', '{today}', '{submitComment}', '{submitBuyer}')"""
    #                 cursor.execute(sql_merchant_comment)
                 
            
    #         for receiveComment in receive_comments_list:  
    #             if receiveComment:   
    #                 # ============================== [Save store data in comment table query ] =======================================
    #                 sql_store_comment = f"""INSERT INTO bom_handover_comment(comment_id, store_date, store_comments, buyer_code_id) VALUES ('{storeID}', '{today}', '{receiveComment}', '{receiveBuyer}')"""
    #                 cursor.execute(sql_store_comment)
              
                
    #         cursor.close()
        
    #         subject = request.POST.get('subject')
    #         mailBody = request.POST.get('mail-body') or ''
    #         to_list = [email.strip() for email in request.POST.get('to', '').split(',')]
    #         cc_list = [email.strip() for email in request.POST.get('cc', '').split(',')]
    #         bcc_list = [email.strip() for email in request.POST.get('bcc', '').split(',')]
    #         files = request.FILES.getlist('pdf_files')  # Get the uploaded files
            
    #         try:
    #             # Create an EmailMessage object
    #             email = EmailMessage(subject, mailBody, None, to_list)

    #             # Add CC and BCC recipients
    #             email.cc = cc_list
    #             email.bcc = bcc_list
                
    #             # Attach the files
    #             for file in files:
    #                 if file.content_type == 'application/pdf' and file.size <= 2 * 1024 * 1024:  # Validate file type and size
    #                     email.attach(file.name, file.read(), file.content_type)
    #                 else:
    #                     messages.error(request, f"File '{file.name}' is not a valid PDF or exceeds 2 MB.")
    #                     return render(request, 'your_template.html')

    #             # Send the email
    #             email.send()

    #             # Display success message
    #             messages.success(request, 'Mail sent successfully!')

    #         except Exception as e:
    #             # Display error message
    #             messages.error(request, 'Mail not sent. Please try again.')
    #             # print(f"Error: {e}")
                         
    #         return redirect(request.get_full_path())    
