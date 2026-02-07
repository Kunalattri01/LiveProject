from collections import defaultdict
from Database.models import * 
from datetime import date, timedelta
from django.core.mail import send_mail
from django.template.loader import render_to_string

def send_cbr_reminder():
    
    reminding_date = date.today() - timedelta(3)
    reminding_cbrs = CBRMt.objects.filter(cbr_date__lte=reminding_date, is_cancel=False)
    
    # Group CBRs by merchant email
    merchant_cbr_details = defaultdict(list)

    for cbr in reminding_cbrs:

        fit_exists = Tna_Mt.objects.filter(cbr_code=cbr).exists()
        # merchant_code = CBRMt.objects.filter(cbr_code = cbr.cbr_code).values('entry_by')
        
        if not fit_exists:
            
            # ordering_buyer = CBRMt.objects.filter(cbr_code = cbr.cbr_code).values('buyer_code__app_buyer_code')
            ordering_buyer = CBRMt.objects.filter(cbr_code = cbr.cbr_code).values('buyer_code__buyer_code').first()
            ordering_buyer = ordering_buyer['buyer_code__buyer_code']
            
            # Fetch concerned employees' email addresses (mail_to and mail_cc)
            concern_employees = Mails.objects.filter(status=True,buyer_code = ordering_buyer).values('mail_to','mail_cc')

            for details in concern_employees:
                
                mail_to_list = [email.strip() for email in details['mail_to'].split(',')] if details['mail_to'] else []
                mail_cc_list = [email.strip() for email in details['mail_cc'].split(',')] if details['mail_cc'] else []
                
                all_recipients = mail_to_list + mail_cc_list

                # Add CBR details to each merchant
                for recipient in all_recipients:
                    merchant_cbr_details[recipient].append({
                        "cbr_code": cbr.cbr_code,
                        "cbr_date": cbr.cbr_date,
                        "buyer_name": cbr.buyer_code.buyer_name,
                        "style_no": cbr.style_no,
                        "order_no": cbr.order_no,
                        "merchant": cbr.entry_by.empname
                    })

    # Send a single email per merchant with their grouped CBR details
    for merchant_email, cbr_details in merchant_cbr_details.items():
        email_subject = "CBR Reminder: Pending CBRs for Action"
        
        # Define dynamic variables for the template
        email_heading = "Fit TNA Pending"
        email_greeting = "Dear Merchant,"
        email_intro = "This is a reminder regarding the CBR details:"
    
        email_body = render_to_string("base/mail_templates/cbr_reminder.html",{
            "email_heading": email_heading,
            "email_greeting": email_greeting,
            "email_intro": email_intro,
            "cbr_details": cbr_details,
        })

        # Send the email to 'mail_to' and include 'mail_cc' in the CC field
        send_mail(
            email_subject,              # Subject of the email
            "",                         # Leave empty as we're using an HTML template
            "appsalert@ishman.biz",   # From email (replace with your actual email)
            [merchant_email],           # Send to the merchant's email
            html_message=email_body,    # Email body in HTML format
            fail_silently=True,
        )

        print(f'Mail Sent Successfully to {merchant_email}')