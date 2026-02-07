from django.db import connection, connections
from collections import defaultdict
from datetime import date
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.core.management.base import BaseCommand
from django.conf import settings


class Command(BaseCommand):
    def handle(self, *args, **kwargs):
        
        help = """ 
                    this send a reminder for the Style Order whose planning of the Size Set & Rnd (2 Pcs) is done and Plan Date is Passed 
                    and the actual date is still not fill out 
                """

        merchant_data  = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
        factory_data  = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
        
        current_date = date.today()
        
        with connection.cursor() as cursor:
            
            sql_1 = """ Select Mt.RND_SZ_Id, P.Planning_Unit, U.UNIT_NAME, Mt.Buyer_Code, B.Buyer_Name, Mt.Style_No, Mt.Order_No,
                            Dt.Title, Dt.Plan_Date, Dt.Actual_Date, Dt.Approve_Status, Dt.Approval_Date, Dt.Factory_Remark, Dt.Merchant_Remark 
                            from RND_SZ_Approval_Mt Mt
                            JOIN RND_SZ_Approval_Dt Dt on Mt.RND_SZ_Id = Dt.RND_SZ_Id
                            JOIN appsdata.dbo.order_st_mt O ON Mt.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS = O.Order_No and SHIPPED_STATUS = 'I'
                            LEFT JOIN (
                                SELECT DISTINCT Order_No, Planning_Unit 
                                FROM PPC_ALLOCATE
                            ) P ON Mt.Order_No = P.Order_No
                            JOIN Unit U on U.Unit_Code = P.Planning_Unit
                            JOIN Buyer_Mt B on Mt.Buyer_Code = B.App_Buyer_Code
                            where Dt.Actual_Date is null and Dt.Plan_Date <= %s and Dt.Approve_Status != 'approved' """
                            
            # cursor.execute(sql_1)
            cursor.execute(sql_1, (current_date, ))
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

            for row in report_data:
                
                sql_mails = """ SELECT App_Buyer_Code, Mail_To, Mail_CC FROM Mails_Mt WHERE Status = 1 AND APP_BUYER_CODE = %s """
                cursor.execute(sql_mails, (row['Buyer_Code'], ))
                mails_data = [{cursor.description[i][0]: value for i, value in enumerate(row)}for row in cursor.fetchall()]

                if not mails_data:
                    continue

                mail_to_list = [e.strip() for e in (mails_data[0].get('Mail_To') or '').split(',') if e.strip()]
                mail_cc_list = [e.strip() for e in (mails_data[0].get('Mail_CC') or '').split(',') if e.strip()]
                all_recipients = set(mail_to_list + mail_cc_list)
                
                for email in all_recipients:
                    merchant_data[email][row['Buyer_Name']][row['Style_No']].append({
                        'Style_No': row['Style_No'],
                        'Order_No': row['Order_No'],
                        'UNIT_NAME': row['UNIT_NAME'],
                        'Title': row['Title'],
                        'Plan_Date': row['Plan_Date'],
                        'Actual_Date': row['Actual_Date'],
                        'Approve_Status': row['Approve_Status'],
                        'Approval_Date': row['Approval_Date'],
                        # 'Delay_Days': str((row['Actual_Date'] - current_date).days) + ' Days'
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
                    
                    factory_data[email][row['UNIT_NAME']][row['Style_No']].append({
                        'Style_No': row['Style_No'],
                        'Order_No': row['Order_No'],
                        'UNIT_NAME': row['UNIT_NAME'],
                        'Title': row['Title'],
                        'Plan_Date': row['Plan_Date'],
                        'Actual_Date': row['Actual_Date'],
                        'Approve_Status': row['Approve_Status'],
                        'Approval_Date': row['Approval_Date'],
                        # 'Delay_Days': str((row['Actual_Date'] - current_date).days) + ' Days'
                    })
                    
        email_subject = ' Reminder : Below is the list for Rnd or Size Set Pending, Checkout '
        
                    
        for recipient, buyer_data in merchant_data.items():

            email_body = render_to_string('base/mail_templates/Sz_Rnd_Pending.html', {
                'mail_data': dict(buyer_data),
                'recipient' : recipient,
                'current_date' : current_date,
                'title' : ' ** Below is the list for Rnd or Size Set Pending, ** ',
                'thead_data' : ['Style No', 'Order No', 'Unit Name', 'Title', 'Plan Date', 'Actual Date', 'Approve Status', 'Approval Date']
            })

            send_mail(
                subject=email_subject,
                message="",
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[recipient],
                # recipient_list=['developer1@ishman.net'],
                html_message=email_body,
                fail_silently=True,
            )
            
            self.stdout.write(self.style.SUCCESS(f'Mail Sent Successfully Merchant : {recipient}'))
            
        for recipient, buyer_data in factory_data.items():

            email_body = render_to_string('base/mail_templates/Sz_Rnd_Pending.html', {
                'mail_data': dict(buyer_data),
                'recipient' : recipient,
                'current_date' : current_date,
                'title' : ' ** Below is the list for Rnd or Size Set Pending, ** ',
                'thead_data' : ['Style No', 'Order No', 'Unit Name', 'Title', 'Plan Date', 'Actual Date', 'Approve Status', 'Approval Date']
            })

            send_mail(
                subject=email_subject,
                message="",
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[recipient],
                # recipient_list=['developer1@ishman.net'],
                html_message=email_body,
                fail_silently=True,
            )
            
            self.stdout.write(self.style.SUCCESS(f'Mail Sent Successfully Factory : {recipient}'))
            