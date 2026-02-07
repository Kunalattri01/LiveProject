from collections import defaultdict
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.core.management.base import BaseCommand
from django.conf import settings
from django.db import connection
from datetime import date, datetime

class Command(BaseCommand):
    
    help = """                
                Send reminders for Pending Production TNA Plan Of the Order Whose Unit is Planned, Handover Date is Fill 
                    & Plan Delv Date is Provided 
            """
    
    def handle(self, *args, **kwargs):
        
        merchant_data = defaultdict(lambda: defaultdict(list))
        gm_data = defaultdict(lambda: defaultdict(list))
        
        current_date = date.today()

        with connection.cursor() as cursor:
            
            sql_plan_tna = """ Select TRIM(Buyer_Code) AS Buyer_Code, Style_No, Order_No from Production_TNA_Mt """
            cursor.execute(sql_plan_tna)
            Plan_Tna = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            order_no_list = tuple(row['Order_No'] for row in Plan_Tna)
            order_no_str = ', '.join(f"'{o}'" for o in order_no_list)
            
            print('order_no_str :', order_no_str)
            
            sql_handover = f""" Select TRIM(P.Buyer_Name) as Buyer_Code, B.Buyer_Name, P.Style_No, P.Order_No, P.Planning_Unit, U.UNIT_NAME, Min(P.File_Handover_Date) as File_Handover_Date, 
                                    Min(P.Plan_Delivery_Date) as Plan_Delivery_Date 
                                    from PPC_ALLOCATE P
									JOIN Buyer_Mt B ON TRIM(P.Buyer_Name) = B.App_Buyer_Code
                                    JOIN UNIT U ON P.Planning_Unit = U.UNIT_CODE
                                    JOIN appsdata.dbo.ORDER_ST_MT O ON P.ORDER_NO COLLATE SQL_Latin1_General_CP1_CI_AS = O.Order_No and 
                                    P.STYLE_NO COLLATE SQL_Latin1_General_CP1_CI_AS = O.Style_No and TRIM(P.Buyer_Name) COLLATE SQL_Latin1_General_CP1_CI_AS = TRIM(O.BUYER_CODE)
                                    and O.Shipped_Status = 'I'
                                    where P.File_Handover_Date is not null and P.File_Handover_Date < '{current_date}' and P.Plan_Delivery_Date is not null and P.Order_No NOT In({order_no_str})  
                                    Group by P.Style_No, P.Order_No, P.Planning_Unit, P.Buyer_Name, U.UNIT_NAME, B.Buyer_Name
                            """
                            
            cursor.execute(sql_handover)
            Pending_Proc_Plan = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            print('Pending_Proc_Plan :', Pending_Proc_Plan)
            for row in Pending_Proc_Plan:
                
                sql_mails = """ SELECT App_Buyer_Code, Mail_To, Mail_CC FROM Mails_Mt WHERE Status = 1 AND APP_BUYER_CODE = %s """
                cursor.execute(sql_mails, (row['Buyer_Code'], ))
                mails_data = [{cursor.description[i][0]: value for i, value in enumerate(row)}for row in cursor.fetchall()]
                
                if not mails_data:
                    continue

                mail_to_list = [e.strip() for e in (mails_data[0].get('Mail_To') or '').split(',') if e.strip()]
                mail_cc_list = [e.strip() for e in (mails_data[0].get('Mail_CC') or '').split(',') if e.strip()]
                all_recipients = set(mail_to_list + mail_cc_list)

                for email in all_recipients:
                    merchant_data[email][row['Buyer_Name']].append({
                        'Style_No': row['Style_No'],
                        'Order_No': row['Order_No'],
                        'UNIT_NAME': row['UNIT_NAME'],
                        'File_Handover_Date': row['File_Handover_Date'],
                        'Plan_Delivery_Date': row['Plan_Delivery_Date'],
                        'Delay_Days': str((row['File_Handover_Date'] - current_date).days) + ' Days'
                    })
                    
                                
                sql_unit_mail = """ Select UNIT_NAME, GM_MAIL, PPM_MAIL_TO from UNIT_MAILS_MT WHERE UNIT_CODE = %s AND UNIT_STATUS = 1 """
                cursor.execute(sql_unit_mail, (row['Planning_Unit'], ))
                unit_mail_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                
                if not unit_mail_data:
                    continue
                
                gm_mail_list = [e.strip() for e in (unit_mail_data[0].get('GM_MAIL') or '').split(',') if e.strip()]
                ppm_mail_list = [e.strip() for e in (unit_mail_data[0].get('PPM_MAIL_TO') or '').split(',') if e.strip()]
                all_GM_recipients = set(gm_mail_list + ppm_mail_list)
                
                for email in all_GM_recipients:
                    
                    gm_data[email][row['UNIT_NAME']].append({
                        'Buyer_Name': row['Buyer_Name'],
                        'Style_No': row['Style_No'],
                        'Order_No': row['Order_No'],
                        'UNIT_NAME': row['UNIT_NAME'],
                        'File_Handover_Date': row['File_Handover_Date'],
                        'Plan_Delivery_Date': row['Plan_Delivery_Date'],
                        'Delay_Days': str((row['File_Handover_Date'] - current_date).days) + ' Days'
                    })
                    

            cursor.close()
            
        email_subject = "Reminder: Production TNA Plan Pending for Listed Styles"
        
        for recipient, buyer_data in merchant_data.items():

            email_body = render_to_string('base/mail_templates/pending_prod_fab_plan.html', {
                'buyer_data': dict(buyer_data),
                'recipient' : recipient,
                'thead_data' : ['Style No', 'Order No', 'Unit Name', 'File Handover Date', 'Plan Delv Date', 'Plan Delay Days']
            })

            send_mail(
                subject=email_subject,
                message="",
                from_email=settings.EMAIL_HOST_USER,
                # recipient_list=[recipient],
                recipient_list=[recipient],
                html_message=email_body,
                fail_silently=True,
            )
            self.stdout.write(self.style.SUCCESS(
                f"Mails sent to Merchant : {recipient} for Buyer(s): {', '.join(buyer_data.keys())}"
            ))
            
        for recipient, buyer_data in gm_data.items():
            
            email_body = render_to_string('base/mail_templates/pending_prod_fab_plan.html', {
                'buyer_data': dict(buyer_data),
                'recipient' : recipient,
                'thead_data' : ['Buyer Name','Style No', 'Order No', 'Unit Name', 'File Handover Date', 'Plan Delv Date', 'Plan Delay Days']
            })

            send_mail(
                subject=email_subject,
                message="",
                from_email=settings.EMAIL_HOST_USER,
                # recipient_list=[recipient],
                recipient_list=[recipient],
                html_message=email_body,
                fail_silently=True,
            )
            # print('GM Mail Sent To : ' , recipient)
            self.stdout.write(self.style.SUCCESS(
                f"Mails sent to GM : {recipient} for Buyer(s): {', '.join(buyer_data.keys())}"
            ))