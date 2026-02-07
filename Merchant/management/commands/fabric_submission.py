from django.db import connection
from datetime import date, timedelta
from django.views import View
from collections import defaultdict
from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    
    def handle(self, *args, **options):
        
        help = """
                This function checks whether any fabric submissions were made for approval on the previous day.
                If such submissions are found, it sends an automated email notification to all the concerned persons,
                informing them about the fabric that was sent for approval.

                Key actions performed:
                - Fetches fabric submission records from the previous day
                - Verifies whether they were sent for approval
                - Sends an email summary to relevant Persons or Department (e.g., fabric team, merchandisers, managers)

                This helps ensure timely communication and follow-up on fabric approvals.
            """

    
        # If Current Day is Monday then it ( -2 ) in date else ( -1 )
        last_day = date.today() - timedelta(2) if date.today().weekday() == 0 else date.today() - timedelta(1)

        with connection.cursor() as cursor:
            sql = """ select mt.CP_Id, dt.Id as CP_Dt_Id, TRIM(mt.Buyer_Code) AS BUYER_CODE, B.Buyer_Name, mt.Style_No, mt.Order_No, mt.Color,
                                CASE 
                                    WHEN mt.CP_Type = 'F' THEN 'FRESH'
                                    WHEN mt.CP_Type = 'R' THEN 'RESUBMISSION'
                                    WHEN mt.CP_Type = 'M' THEN 'MODIFIED'
                                    ELSE 'UNKNOWN'
                                END AS CP_Type,
                                mt.Activity_Code, A.Activity_Name, mt.Item_Code, mt.Fabric_Type, 
                                dt.Process, I.Field_Title, dt.Completion_Date,  A3.Completion_Date as Target_Rcv_Date, R.Remark
                            from Internal_CP_Mt mt
                            join Internal_CP_Dt dt on mt.CP_Id = dt.CP_Id and dt.Process In(2,4)
                            join Input_Generation I on dt.Process = I.Field_id and dt.Activity_Code = I.Description -- and I.Field_Title Not IN ('EMB SUBMIT TO VENDOR', 'BL SUBMIT TO SUPPLIER') 
                            join Buyer_Mt B on TRIM(mt.Buyer_Code) = B.App_Buyer_Code
                            join FabricActivity A on dt.Activity_Code = A.Code_Id
                            join appsdata.dbo.order_st_mt O on mt.Order_No = O.ORDER_NO and O.SHIPPED_STATUS = 'I'
                            left join Internal_CP_Remark R on dt.CP_Id = R.CP_Id and dt.Id = CP_Dt_Id
                            Left Join (
                                select mt.Buyer_Code, mt.Style_No, mt.Order_No, mt.CP_Type, mt.Activity_Code, mt.Item_Code, dt.Completion_Date, dt.Process from Internal_CP_Mt mt
                                    join Internal_CP_Dt dt on mt.CP_Id = dt.CP_Id and dt.Process = 3
                            )A3 On A3.Style_No = mt.Style_No and A3.Order_No = mt.Order_No and mt.CP_Type = A3.CP_Type and mt.Activity_Code = A3.Activity_Code and mt.Item_Code = A3.Item_Code and mt.Buyer_Code = A3.Buyer_Code
                            Left Join (
                                select mt.Buyer_Code, mt.Style_No, mt.Order_No, mt.CP_Type, mt.Activity_Code, mt.Item_Code, dt.Completion_Date, dt.Process from Internal_CP_Mt mt
                                    join Internal_CP_Dt dt on mt.CP_Id = dt.CP_Id and dt.Process = 4 and Completion_Date is null --and mt.Buyer_Code = 'SPF' Order by mt.Order_No
                            )A2 On A2.Style_No = mt.Style_No and A2.Order_No = mt.Order_No and mt.CP_Type = A2.CP_Type and mt.Activity_Code = A2.Activity_Code and mt.Item_Code = A2.Item_Code and mt.Buyer_Code = A2.Buyer_Code
                            where  -- mt.Buyer_Code = 'SPF' AND
                                dt.Process = 2 AND dt.Completion_Date = '2025-03-15' --- Codn for submit to fabric team
                                and A2.Process = 4 and A2.Completion_Date is  null --- Codn for rcv to mearchant team
                            Order by mt.Order_No
            """
            
            cursor.execute(sql)
            data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            buyer_code_list = [row['BUYER_CODE'].strip() for row in data]
            buyer_code_str = ', '.join(f"'{b}'" for b in buyer_code_list)
            
            
            concern_mail = f""" SELECT App_Buyer_Code, Mail_To, Mail_CC, Fabric_Head_Mail, Fabric_Merch_Mail FROM Mails_Mt 
                                    WHERE App_Buyer_Code IN ({buyer_code_str}) and Status = 1 """
            cursor.execute(concern_mail)
            mail_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
            
            
        final_data = defaultdict(lambda: defaultdict(list))
        
        
        for row in data:
            for item in mail_data:
                if row['BUYER_CODE'] == item['App_Buyer_Code']:
                    
                    emails = []
                    if item['Mail_To']:
                        emails += [e.strip() for e in item['Mail_To'].split(',')]
                    if item['Mail_CC']:
                        emails += [e.strip() for e in item['Mail_CC'].split(',')]
                    if item['Fabric_Head_Mail']:
                        emails += [e.strip() for e in item['Fabric_Head_Mail'].split(',')]
                    if item['Fabric_Merch_Mail']:
                        emails += [e.strip() for e in item['Fabric_Merch_Mail'].split(',')]

                    # Remove empty and duplicate emails
                    unique_emails = set(filter(None, emails))
                    
                    for email in unique_emails:
                        final_data[email][row['BUYER_CODE']].append({
                            'Buyer_Name': row['Buyer_Name'],
                            'Style_No': row['Style_No'],
                            'Order_No': row['Order_No'],
                            'Color': row['Color'],
                            'CP_Type': row['CP_Type'],
                            'Activity_Name': row['Activity_Name'],
                            'Item_Code': row['Item_Code'],
                            'Fabric_Type': row['Fabric_Type'],
                            'Field_Title': row['Field_Title'],
                            'Completion_Date': row['Completion_Date'],
                            'Target_Rcv_Date': row['Target_Rcv_Date'],
                            'Remark': row['Remark']
                        })

        for email, details in final_data.items():
            
            recipient = email
            email_subject =  "Reminder: The Following Listed Styles Fabric Has been submitted To Fabric Team"
            
            mail_title = " Note : Details of Fabric Handover To Fabric Team for Processing "
            thead = ['Style No', 'Order No', 'Color', 'CP Type', 'Activity Name', 'Item Code', 'Fab Type', 'Activity', 'Subm. Date', 'Exp. Rcv Date', 'Remark' ]
            
            email_body = render_to_string('base/mail_templates/fab_approvals.html',{'email_data': dict(details), 'recipient': email, 'thead': thead, 'mail_title': mail_title})
                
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