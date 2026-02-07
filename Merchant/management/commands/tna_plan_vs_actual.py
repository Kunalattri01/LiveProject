from django.core.management.base import BaseCommand
from datetime import datetime
from django.db import connection
from collections import defaultdict
from django.core.mail import EmailMessage
from django.conf import settings

class Command(BaseCommand):
    help = 'Send summary reminders for TNA activities'

    def handle(self, *args, **kwargs):
        
        current_date = datetime.now().date()
        email_tna_activities = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))

        with connection.cursor() as cursor:
            
            sql_1 = "SELECT Tna_code FROM Tna_Mt"
            cursor.execute(sql_1)
            data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

            for row in data:
                # tna_dtl = f"""
                #     SELECT m.tna_code, m.Style_No, m.buyer_code, b.Buyer_Name, d.Sub_Activity, 
                #            a.Activity_Name, s.Sub_Activity_Name, d.Activity, d.Plan_Date, 
                #            d.Actual_Date, getdate()
                #     FROM Tna_Mt m
                #     JOIN Tna_dt d ON m.tna_code = d.tna_code 
                #     JOIN Buyer_Mt b ON m.Buyer_Code = b.Buyer_Code
                #     JOIN Sub_Activity_Mt s ON d.Sub_Activity = s.Sub_Activity_Id AND d.Activity = s.Activity_Id
                #     JOIN Activity_Mt a ON d.Activity = a.Activity_Id
                #     WHERE m.Tna_code = '{row['Tna_code']}' and d.Tna_Status = 1 --- and m.Cbr_Code in (select cbr_code from CBR_Mt where closed_status = 0) 
                # """
                
                tna_dtl = f""" SELECT m.tna_code, m.Style_No, m.Order_No, MT.MERCHANDISER, m.buyer_code, b.Buyer_Name, d.Sub_Activity, 
                                        a.Activity_Name, s.Sub_Activity_Name, d.Activity, d.Plan_Date, 
                                        d.Actual_Date, getdate()
                                    FROM Tna_Mt m
                                    JOIN Tna_dt d ON m.tna_code = d.tna_code 
                                    JOIN Buyer_Mt b ON m.Buyer_Code = b.Buyer_Code
                                    JOIN Sub_Activity_Mt s ON d.Sub_Activity = s.Sub_Activity_Id AND d.Activity = s.Activity_Id
                                    JOIN Activity_Mt a ON d.Activity = a.Activity_Id
                                    --- JOIN appsdata.dbo.order_st_mt O on m.Order_No = o.ORDER_NO COLLATE Latin1_General_CI_AS
                                    -- Split m.Order_No into a derived table of individual order numbers
                                    JOIN (
                                        SELECT DISTINCT value AS Order_No, tna_code
                                        FROM Tna_Mt
                                        CROSS APPLY STRING_SPLIT(Order_No, ',')
                                    ) AS split_order
                                        ON m.tna_code = split_order.tna_code
                                    JOIN appsdata.dbo.order_st_mt O 
                                        ON split_order.Order_No COLLATE Latin1_General_CI_AS = O.Order_No
                                        AND O.SHIPPED_STATUS = 'I'
                                    JOIN appsdata.dbo.ORDER_MT MT on split_order.Order_No = MT.ORDER_NO
                                    WHERE m.Tna_code = '{row['Tna_code']}' and d.Tna_Status = 1 --- and m.Cbr_Code in (select cbr_code from CBR_Mt where closed_status = 0) 
                    """
                cursor.execute(tna_dtl)
                tna_dt_Data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

                for item in tna_dt_Data:
                    if item['Actual_Date'] is None and item['Plan_Date'] <= current_date:
                        
                        # rights = f"SELECT Mail_To, Mail_CC FROM Mails_Mt WHERE Status = '1' AND Buyer_Code = '{item['buyer_code']}'"
                        rights = f"SELECT Mail_To, Mail_CC, Merchant_Head FROM Mails_Mt WHERE Status = '1' AND Buyer_Code = '{item['buyer_code']}'"
                        cursor.execute(rights)
                        result = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

                        if result:
                            
                            mail_to_list = [email.strip() for email in result[0]['Mail_To'].split(',')] if result[0]['Mail_To'] else []
                            mail_CC_list = [email.strip() for email in result[0]['Mail_CC'].split(',')] if result[0]['Mail_CC'] else []
                            all_recepients = mail_to_list + mail_CC_list

                            for email in all_recepients:
                                # if item['MERCHANDISER'] ==
                                email_tna_activities[email][item['Buyer_Name']][item['tna_code']].append({
                                    'Style_No': item['Style_No'],
                                    'Activity_Name': item['Activity_Name'],
                                    'Sub_Activity_Name': item['Sub_Activity_Name'],
                                    'Plan_Date': item['Plan_Date'],
                                    'Actual_Date': item['Actual_Date'],
                                })

        for recipient_email, buyer_data in email_tna_activities.items():
            email_subject = " Pending TNA Activities"
            email_body = """
                <html>
                <body>
                    <p>Dear Recipient,</p>
                    <p>Here is the summary of your TNA activities:</p>
            """
            for buyer_name, tna_activities in buyer_data.items():
                email_body += f"<h2>Buyer: {buyer_name}</h2>"
                for tna_code, activities in tna_activities.items():
                    style_no = activities[0]['Style_No']
                    email_body += f"<h3>TNA Code: {tna_code}, Style No: {style_no}</h3>"
                    email_body += "<table border='1' cellpadding='5' cellspacing='0' style='border-collapse: collapse;'>"
                    email_body += """
                        <thead>
                            <tr>
                                <th>Activity</th>
                                <th>Sub Activity</th>
                                <th>Planned Date</th>
                                <th>Actual Date</th>
                            </tr>
                        </thead>
                        <tbody>
                    """
                    for activity in activities:
                        
                        # plan_date = activity['Plan_Date']
                        # actual_date = activity['Actual_Date'] or 'Not Yet Completed'

                        # Set text color conditionally
                        text_color = "black" if activity['Plan_Date'] == current_date else "red"
                        cell_style = f"color: {text_color}; background-color: yellow;" if activity['Plan_Date'] == current_date else f"color: {text_color};"
                        
                        email_body += f"""
                            <tr>
                                <td>{activity['Activity_Name']}</td>
                                <td>{activity['Sub_Activity_Name']}</td>
                                <td style="{cell_style}">{activity['Plan_Date']}</td>
                                <td>{activity['Actual_Date'] or 'Not Yet Completed'}</td>
                            </tr>
                        """
                    email_body += "</tbody></table><br>"
            email_body += """
                </body>
                </html>
            """
            # if recipient_email in ['erpimp@ishman.net', 'sonal@ishman.net']:
                    
            email = EmailMessage(
                subject=email_subject,
                body=email_body,
                from_email= settings.EMAIL_HOST_USER,
                to=[recipient_email],
                # to=['developer1@ishman.net'],
            )
            email.content_subtype = "html"
            email.send()
            self.stdout.write(f"Mails sent to: {recipient_email} for Buyer(s): {[Buyer_Name for Buyer_Name, _ in buyer_data.items()]}")
