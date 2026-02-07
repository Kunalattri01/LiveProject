from django.core.management.base import BaseCommand
from django.db import connection
from collections import defaultdict
from django.template.loader import render_to_string
from django.core.mail import EmailMessage
import datetime

class Command(BaseCommand):
    help = 'Send BOM reminder emails for entries older than 18 days'

    def handle(self, *args, **kwargs):
        with connection.cursor() as cursor:
            today = datetime.datetime.now().strftime('%Y-%m-%d')
            self.stdout.write(f'Today: {today}')
            
            # Fetch warning emails
            sql_warn = f""" SELECT buyer_code, style_no, order_no, bom_entry_date, DATEDIFF(DAY, bom_entry_date, '{today}') as delay_days, merchandiser 
                                FROM bomhandover 
                                WHERE bom_submitted = 0 AND DATEDIFF(DAY, bom_entry_date, '{today}') >= 25 and SHIPPED_STATUS = 'I'
                                ORDER BY merchandiser
                        """
            cursor.execute(sql_warn)
            warn_mail = [
                {cursor.description[i][0]: value for i, value in enumerate(row)}
                for row in cursor.fetchall()
            ]
            self.stdout.write(f'Warn mail: {warn_mail}')
            
            # Fetch merchant mails
            sql_mails = "SELECT Merchant_Head, Mail_To, Mail_CC, Accessories_Mail FROM mails_mt"
            cursor.execute(sql_mails)
            merchant_mails = [
                {cursor.description[i][0]: value for i, value in enumerate(row)}
                for row in cursor.fetchall()
            ]
            self.stdout.write(f'Merchant mails: {merchant_mails}')
            
            # Group emails by merchandiser
            grouped_warn_mail = defaultdict(list)
            for item in warn_mail:
                grouped_warn_mail[item["merchandiser"]].append(item)
            grouped_warn_mail = list(grouped_warn_mail.items()) or None

            if grouped_warn_mail:
                # Send individual emails to merchants
                for merchant in grouped_warn_mail:
                    subject = "BOM Handover Submission Pending"
                    body = render_to_string('base/mail_templates/merchant-mail.html', {
                        'merchant': merchant,
                    })
                    to_list = list({
                        email.strip()
                        for item in merchant_mails
                        if item['Merchant_Head'] == merchant[0]
                        for email in item['Mail_To'].split(",")
                    }) or None
                    self.stdout.write(f'Sending email to: {to_list}')
                    if to_list:
                        email = EmailMessage(subject, body, None, to_list)
                        email.content_subtype = 'html'
                        email.send()

                # Send CC email with all grouped data
                subject = "BOM Handover Submission Pending"
                body = render_to_string('base/mail_templates/cc-mail.html', {
                    'grouped_warn_mail': grouped_warn_mail,
                })
                # cc_list = list({
                #     email.strip()
                #     for item in merchant_mails
                #     for email in item['Mail_CC'].split(",")
                # }) or None
                cc_list = list({
                    email.strip()
                    for item in merchant_mails
                    for email in (item['Mail_CC'] + ',' + item['Accessories_Mail']).split(",")
                }) or None
                self.stdout.write(f'Sending CC email to: {cc_list}')
                if cc_list:
                    email = EmailMessage(subject, body, None, None)
                    email.cc = cc_list
                    email.content_subtype = 'html'
                    email.send()
