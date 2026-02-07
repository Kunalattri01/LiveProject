from datetime import timedelta, datetime
from django.db import connection
from collections import defaultdict
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    
    def handle(self, *args, **options):
    
        reminding_date = datetime.now().date() - timedelta(1)
        mailing_data = defaultdict(lambda: defaultdict(list))
        
        with connection.cursor() as cursor:
            sql = """ select P.*, M.Mail_To, M.Mail_CC, M.QA_Tech_Mail, M.Accessories_Mail,  U.PPM_MAIL_CC, U.PPM_MAIL_TO, B.Buyer_Name, N.UNIT_NAME
                        from PPM_MT P
                        JOIN Mails_Mt M ON P.BUYER_CODE = M.App_Buyer_Code AND M.Status = 1
                        JOIN Buyer_Mt B ON P.BUYER_CODE = B.App_Buyer_Code
                        JOIN Unit_Mails_Mt U ON P.UNIT_CODE = U.UNIT_CODE AND UNIT_STATUS = 1
                        JOIN Unit N ON P.UNIT_CODE = N.UNIT_CODE
                        where 
                            P.PPM_DATE = %s """
            cursor.execute(sql,(reminding_date, ))
            ppm_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
        for row in ppm_data:
            emails = []
            
            if row['Mail_To']:
                emails += [e.strip() for e in row['Mail_To'].split(',')]
            if row['Mail_CC']:
                emails += [e.strip() for e in row['Mail_CC'].split(',')]
            if row['QA_Tech_Mail']:
                emails += [e.strip() for e in row['QA_Tech_Mail'].split(',')]
            if row['Accessories_Mail']:
                emails += [e.strip() for e in row['Accessories_Mail'].split(',')]
            if row['PPM_MAIL_CC']:
                emails += [e.strip() for e in row['PPM_MAIL_CC'].split(',')]
            if row['PPM_MAIL_TO']:
                emails += [e.strip() for e in row['PPM_MAIL_TO'].split(',')]
                        
            unique_mails = set(filter(None, emails))
            
            for email in unique_mails:
                mailing_data[email][row['Buyer_Name']].append({
                    'STYLE_NO': row['STYLE_NO'],
                    'ORDER_NO': row['ORDER_NO'],
                    'UNIT_NAME': row['UNIT_NAME'],
                    'PPM_DATE': row['PPM_DATE'],
                    'SCHEDULE_DATE': row['SCHEDULE_DATE'],
                    'MEET_LINK': row['MEET_LINK'],
                    
                })

        for email , details in mailing_data.items():
            recipient = email
            email_subject = "Reminder : The PPM for the Mentioned Styles has Succesfully Scheduled"
            
            mail_title = 'Note : Reminder for the PPM Scheduled'
            email_body = render_to_string('base/mail_templates/ppm_reminder.html',{'email_data': dict(details), 'recipient': email, 'mail_title': mail_title})
            
            send_mail(
                email_subject,
                "",
                settings.EMAIL_HOST_USER,
                [recipient],
                html_message = email_body,
                fail_silently=True,
            )
            
            self.stdout.write(self.style.SUCCESS(
                f"Mails sent to: {recipient} for Buyer(s): {', '.join(details.keys())}"
            ))
