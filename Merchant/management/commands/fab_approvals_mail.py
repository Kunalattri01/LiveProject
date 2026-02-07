from django.db import connection
from datetime import date
from collections import defaultdict
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    
    def handle(self, *args, **options):
        
        help = """  This command checks for pending fabric activity submissions that were sent to 
                        the fabric team but have not yet been received by the merchant team. It sends reminder 
                        emails to the concerned buyer teams and fabric heads. """
            
        current_date = date.today()
        
        final_data = defaultdict(lambda: defaultdict(list))
        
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
                            dt.Process = 2 AND dt.Completion_Date IS NOT NULL --- Codn for submit to fabric team
                            and A2.Process = 4 and A2.Completion_Date is null --- Codn for rcv to mearchant team
                            and A3.Completion_Date <= %s -- codn for Target_date must be less than or equals to current date
                        Order by mt.Order_No  """
                            
            cursor.execute(sql,(current_date,))
            data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            buyer_code_list = list(set(row['BUYER_CODE'] for row in data))
            buyer_code_str = ",".join(f"'{code}'" for code in buyer_code_list)
            
            
            concern_mail = f""" SELECT App_Buyer_Code, Mail_To, Mail_CC, Fabric_Head_Mail, Fabric_Merch_Mail FROM Mails_Mt 
                                WHERE App_Buyer_Code IN ({buyer_code_str}) and Status = 1 """
            cursor.execute(concern_mail)
            mail_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
        
        for row in data:
            for item in mail_data:
                if row['BUYER_CODE'] == item['App_Buyer_Code']:
                    
                    # Collect and clean all email addresses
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
                        final_data[email][row['Buyer_Name']].append({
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
                            'Remark': row['Remark'],
                        })
        # print('final_data',final_data)
                    
        for email, details in final_data.items():
            
            mail_title = " Note : Details of Fabric Not Handover to Merchant Yet "
            thead = ['Style No', 'Order No', 'Color', 'CP Type', 'Activity Name', 'Item Code', 'Fab Type', 'Activity', 'Subm. Date', 'Exp. Rcv Date', 'Remark' ]
            
            recipient = email
            
            email_subject =  "Reminder: Pending Submissions to Merchant Team From the Fabric Team / Supplier"
            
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
        
        