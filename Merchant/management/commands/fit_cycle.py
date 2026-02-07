from collections import defaultdict
from datetime import date, timedelta
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.core.management.base import BaseCommand
from Database.models import CBRMt, Tna_Mt, Mails
from django.conf import settings
from django.db import connection

class Command(BaseCommand):
    help = "Send reminders for pending CBRs"

    def handle(self, *args, **kwargs):
        
        reminding_date = date.today() - timedelta(3)
        reminding_cbrs = CBRMt.objects.filter(cbr_date__lte = reminding_date, is_cancel=False)
        
        with connection.cursor() as cursor:
            sql = f""" select mt.*, b.Buyer_Name, e.EmpName as Merchant_Name from Sample_Inquiry_Mt mt
							  join Buyer_Mt b on mt.Buyer_Code = b.App_Buyer_Code
							  join EmployeeDetails e on mt.Merchant_Code = e.EmpCode
							  where Closed_Status = 1 and CAST(Closed_Datetime as Date) <= '{reminding_date}' order by b.Buyer_Name """
            cursor.execute(sql)
            reminding_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()

        # Group CBRs by merchant email
        merchant_cbr_details = defaultdict(list)

        # for cbr in reminding_cbrs:
        for cbr in reminding_data:
            inq_code = cbr['INQ_Code']
            # fit_exists = Tna_Mt.objects.filter(cbr_code=cbr).exists()
            fit_exists = Tna_Mt.objects.filter(inq_code = inq_code).exists()

            if not fit_exists:
                # ordering_buyer = CBRMt.objects.filter(cbr_code=cbr.cbr_code).values('buyer_code__buyer_code').first()
                # ordering_buyer = ordering_buyer['buyer_code__buyer_code']
                
                ordering_buyer = cbr['Buyer_Code']

                # Fetch concerned employees' email addresses (mail_to and mail_cc)
                # concern_employees = Mails.objects.filter(status=True, buyer_code=ordering_buyer).values('mail_to', 'mail_cc')
                concern_employees = Mails.objects.filter(status=True, app_buyer_code = ordering_buyer).values('mail_to', 'mail_cc')

                for details in concern_employees:
                    mail_to_list = [email.strip() for email in details['mail_to'].split(',')] if details['mail_to'] else []
                    mail_cc_list = [email.strip() for email in details['mail_cc'].split(',')] if details['mail_cc'] else []

                    all_recipients = mail_to_list + mail_cc_list

                    # Add CBR details to each merchant
                    # for recipient in all_recipients:
                    #     merchant_cbr_details[recipient].append({
                    #         "cbr_code": cbr.cbr_code,
                    #         "cbr_date": cbr.cbr_date,
                    #         "buyer_name": cbr.buyer_code.buyer_name,
                    #         "style_no": cbr.style_no,
                    #         "order_no": cbr.order_no,
                    #         "merchant": cbr.entry_by.empname
                    #     })
                    for recipient in all_recipients:
                        merchant_cbr_details[recipient].append({
                            "cbr_code": inq_code,
                            "cbr_date": cbr['Order_Rcv_Date'],
                            "buyer_name": cbr['Buyer_Name'],
                            "style_no": cbr['Style_No'],
                            "order_no": cbr['Order_No'],
                            "merchant": cbr['Merchant_Name']
                        })

        # Send a single email per merchant with their grouped CBR details
        for merchant_email, cbr_details in merchant_cbr_details.items():
            email_subject = "FIT TNA PENDING DETAILS"

            # Define dynamic variables for the template
            email_heading = "Fit TNA Pending"
            email_greeting = "Dear Sir/Mam,"
            email_intro = "Reminder: Below style is pending for FIT cycle."

            email_body = render_to_string("base/mail_templates/cbr_reminder.html", {
                "email_heading": email_heading,
                "email_greeting": email_greeting,
                "email_intro": email_intro,
                "cbr_details": cbr_details,
            })

            # Send the email to 'mail_to' and include 'mail_cc' in the CC field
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

        if not merchant_cbr_details:
            self.stdout.write(self.style.WARNING("No pending CBRs to remind today."))
