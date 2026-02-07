from collections import defaultdict
import datetime
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.core.management.base import BaseCommand
from Database.models import CBRMt, Mails
from django.conf import settings
from django.db import connection

class Command(BaseCommand):
    help = "Send automated emails for today's CBRs"

    def handle(self, *args, **kwargs):
        checking_date = (datetime.datetime.now().date() - datetime.timedelta(1))
        last_date = checking_date.strftime("%B %d, %Y")  # Example: "December 23, 2024"

        # Fetch today's CBRs
        # today_generated_cbr = CBRMt.objects.filter(cbr_date = checking_date, is_cancel = False).values(
        #     'cbr_code', 'cbr_date', 'style_no', 'order_no', 'entry_by__empname', 'buyer_code_id', 'buyer_code_id__buyer_name'
        # )
        
        with connection.cursor() as cursor:
            sql = """ select mt.INQ_Code, CAST(mt.Closed_Datetime as Date) as Closed_Date, mt.Style_No, mt.Order_No, mt.Entry_by, e.EmpName , mt.Buyer_Code, b.Buyer_Name from Sample_Inquiry_Mt mt
                             join Buyer_Mt b on mt.Buyer_Code = b.App_Buyer_Code
                             join EmployeeDetails e on mt.Entry_by = e.EmpCode 
                             where mt.Closed_Status = 1 and CAST(mt.Closed_Datetime as Date) = %s """
                            
            cursor.execute(sql,(last_date,))
            # cursor.execute(sql)
            closed_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()

        fresh_cbrs = defaultdict(list)

        if closed_data:
            for row in closed_data:
                # ordering_buyers = row['buyer_code_id']
                # concerning_persons = Mails.objects.filter(buyer_code=ordering_buyers).values('mail_to', 'mail_cc')
                ordering_buyers = row['Buyer_Code']
                concerning_persons = Mails.objects.filter(app_buyer_code=ordering_buyers).values('mail_to', 'mail_cc')

                for mails in concerning_persons:
                    mail_to_list = [detail.strip() for detail in mails['mail_to'].split(',')] if mails['mail_to'] else []
                    mail_cc_list = [detail.strip() for detail in mails['mail_cc'].split(',')] if mails['mail_cc'] else []

                    all_recipients = mail_to_list + mail_cc_list

                    for recipient in all_recipients:
                        fresh_cbrs[recipient].append({
                            # "cbr_code": row['cbr_code'],
                            # "cbr_date": row['cbr_date'],
                            # "buyer_name": row['buyer_code_id__buyer_name'],
                            # "style_no": row['style_no'],
                            # "order_no": row['order_no'],
                            # "merchant": row['entry_by__empname']
                            "cbr_code": row['INQ_Code'],
                            "cbr_date": row['Closed_Date'],
                            "buyer_name": row['Buyer_Name'],
                            "style_no": row['Style_No'],
                            "order_no": row['Order_No'],
                            "merchant": row['EmpName']
                        })

            for merchant_email, cbr_details in fresh_cbrs.items():
                email_subject = "ORDER BOOKING DETAIL"
                email_heading = "ORDER BOOKING/CLOSED"
                email_greeting = "Dear Sir/Mam,"
                email_intro = f"This is a auto generated mail on {last_date}:"

                email_body = render_to_string("base/mail_templates/cbr_reminder.html", {
                    "email_heading": email_heading,
                    "email_greeting": email_greeting,
                    "email_intro": email_intro,
                    "cbr_details": cbr_details,
                })

                send_mail(
                    email_subject,
                    "",
                    # "appsalert@ishman.biz",
                    settings.EMAIL_HOST_USER,
                    [merchant_email],
                    html_message=email_body,
                    fail_silently=True,
                )

                self.stdout.write(self.style.SUCCESS(f'Mail Sent Successfully to {merchant_email}'))

        else:
            self.stdout.write(self.style.WARNING("No CBRs generated today to send reminders."))
