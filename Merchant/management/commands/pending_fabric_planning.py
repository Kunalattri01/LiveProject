# your_app/management/commands/fabric_planning.py

from django.core.management.base import BaseCommand
from datetime import date
from django.db import connection, connections
from collections import defaultdict
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings

class Command(BaseCommand):
    help = 'Sends reminder emails for fabric planning pending styles.'

    def handle(self, *args, **options):
        
        current_date = date.today()
        final_data = defaultdict(lambda: defaultdict(list))
        
        # Fetch planned fabric data
        with connection.cursor() as cursor:
            sql = """
                SELECT mt.Is_Process, mt.BUYER_CODE, b.BUYER_NAME, mt.STYLE_NO, mt.ORDER_NO, mt.DELIVERY_DATE, dt.ITEM_CODE, SUM(dt.Plan_Qty) AS PLAN_QTY 
                FROM Fabric_TNA_Mt mt 
                JOIN Fabric_TNA_Dt dt ON mt.Tna_Id = dt.Tna_Id
                JOIN Buyer_Mt b ON mt.BUYER_CODE = b.APP_BUYER_CODE
                WHERE mt.DELIVERY_DATE > %s
                GROUP BY mt.Is_Process, mt.BUYER_CODE, b.BUYER_NAME, mt.STYLE_NO, mt.ORDER_NO, mt.DELIVERY_DATE, dt.ITEM_CODE
            """
            cursor.execute(sql, (current_date,))
            planned_data = [
                {cursor.description[i][0]: value for i, value in enumerate(row)}
                for row in cursor.fetchall()
            ]

        # Fetch data from ORACLE
        with connections['ORACLE'].cursor() as cursor:
            oracle = f"""
                SELECT distinct TRIM(S.BUYER_CODE) AS BUYER_CODE, b.BUYER_NAME, S.STYLE_NO, S.ORDER_NO, S.DELIVERY_DATE ----, M.ITEM_CODE 
                FROM ORDER_ST_MT S
                JOIN MERCH_ORDER_COLOR_DT M ON S.ORDER_NO = M.ORDER_NO AND S.STYLE_NO = S.STYLE_NO
                JOIN BUYER_MT b ON TRIM(S.BUYER_CODE) = TRIM(b.BUYER_CODE)
                WHERE SHIPPED_STATUS = 'I' AND S.DELIVERY_DATE > TO_DATE('{current_date}', 'YYYY-MM-DD')
                ORDER BY S.ORDER_NO
            """
            cursor.execute(oracle)
            oracle_data = [
                {cursor.description[i][0]: value for i, value in enumerate(row)}
                for row in cursor.fetchall()
            ]
        
        result = []
        for item in oracle_data:
            if not any(
                row['BUYER_CODE'] == item['BUYER_CODE'] and row['ORDER_NO'] == item['ORDER_NO'] and row['STYLE_NO'] == item['STYLE_NO']
                for row in planned_data
            ):
                result.append({
                    'BUYER_CODE': item['BUYER_CODE'],
                    'Details': [{
                        'BUYER_NAME': item['BUYER_NAME'],
                        'STYLE_NO': item['STYLE_NO'],
                        'ORDER_NO': item['ORDER_NO'],
                        'DELIVERY_DATE': item['DELIVERY_DATE'],
                    }]
                })
                
        with connection.cursor() as cursor:
            for detail in result:
                buyer_code = detail['BUYER_CODE']
                buyer_detail = detail['Details'][0]
                buyer_name = buyer_detail['BUYER_NAME']

                cursor.execute(
                    "SELECT Mail_To, Mail_CC, Fabric_Merch_Mail FROM Mails_Mt WHERE Status = 1 AND APP_BUYER_CODE = %s",
                    (buyer_code,)
                )
                mails_data = [
                    {cursor.description[i][0]: value for i, value in enumerate(row)}
                    for row in cursor.fetchall()
                ]

                if not mails_data:
                    continue

                mail_to_list = [e.strip() for e in (mails_data[0].get('Mail_To') or '').split(',') if e.strip()]
                mail_cc_list = [e.strip() for e in (mails_data[0].get('Mail_CC') or '').split(',') if e.strip()]
                fabric_merch_list = [e.strip() for e in (mails_data[0].get('Fabric_Merch_Mail') or '').split(',') if e.strip()]
                all_recipients = set(mail_to_list + mail_cc_list + fabric_merch_list)

                for email in all_recipients:
                    final_data[email][buyer_name].append({
                        'STYLE_NO': buyer_detail['STYLE_NO'],
                        'ORDER_NO': buyer_detail['ORDER_NO'],
                        'DELIVERY_DATE': buyer_detail['DELIVERY_DATE'],
                    })

        # Send emails
        for recipient, buyer_data in final_data.items():
            email_subject = "Reminder: Fabric Planning Pending for Listed Styles"

            email_body = render_to_string('base/mail_templates/pending_prod_fab_plan.html', {
                'buyer_data': dict(buyer_data),
                'recipient' : recipient,
                'thead_data' : ['Style No', 'Order No', 'Delv. Date']
            })

            send_mail(
                subject=email_subject,
                message="",
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[recipient],
                html_message=email_body,
                fail_silently=True,
            )
            self.stdout.write(self.style.SUCCESS(
                f"Mails sent to: {recipient} for Buyer(s): {', '.join(buyer_data.keys())}"
            ))
