from django.core.mail import send_mail
from django.template.loader import render_to_string
from datetime import date
from django.db import connection, connections
from collections import defaultdict
from django.conf import settings
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    
    help = """ This script checks the planned fabric deliveries for each style up to today’s date. 
                    It then verifies whether the fabric has been received. If the fabric has not been received by the planned date, 
                        an email notification is sent to the concerned department."""
                    
    def handle(self, *args, **options):
        
        current_date = date.today()

        # ---------------------------------- [ Getting Saved Planning ] ----------------------
        with connection.cursor() as cursor:
            sql = """ 
                        SELECT mt.Tna_Id, TRIM(mt.BUYER_CODE) as BUYER_CODE, b.BUYER_NAME, mt.STYLE_NO, mt.ORDER_NO, mt.IS_PROCESS, 
                                dt.ITEM_CODE, MAX(PLAN_DATE) as PLAN_DATE, SUM(Dt.Plan_Qty) PLAN_QTY 
                        FROM Fabric_TNA_Mt mt
                        JOIN Fabric_TNA_Dt dt on mt.Tna_Id = dt.Tna_Id
                        JOIN Buyer_MT b on TRIM(mt.BUYER_CODE) = b.App_Buyer_Code
                        JOIN appsdata.dbo.order_st_mt O on mt.ORDER_NO = O.Order_No COLLATE Latin1_General_CI_AS and O.SHIPPED_STATUS = 'I'
                        WHERE dt.Plan_Date <= %s
                        GROUP BY mt.Tna_Id, mt.Buyer_Code, b.BUYER_NAME, mt.STYLE_NO, mt.ORDER_NO, mt.Is_Process, dt.Item_Code
                    """
            cursor.execute(sql, (current_date,))
            planned_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            
            buyer_code = tuple(row['BUYER_CODE'] for row in planned_data)
            buyer_code_str = ', '.join(f"'{buyer}'" for buyer in buyer_code)
                
            # ------------------------- [ Getting the Mail to send mail ] -------------------
            concern_mail = f""" SELECT App_Buyer_Code, Mail_To, Mail_CC, Fabric_Head_Mail, Fabric_Merch_Mail FROM Mails_Mt 
                                    WHERE App_Buyer_Code IN ({buyer_code_str}) and Status = 1 """
            cursor.execute(concern_mail)
            mail_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]

            cursor.close()


        # ------------------------ [ Got the Actual Reciving of the Planned Data ] ---------------------------
        
        order_no = tuple(row['ORDER_NO'] for row in planned_data)
        order_no_str = ', '.join(f"'{order}'" for order in order_no)

        with connections['ORACLE'].cursor() as cursor:
            oracle = f"""
                SELECT M.RCV_NO, TRUNC(M.RCV_DATE) as RCV_DATE, M.VENDOR_CODE, SUM(D.QTY) as RCV_QTY, 
                    D.STYLE_NO, D.ORDER_NO, D.PO_NO, D.ITEM_CODE
                FROM RCV_ORD_DT D
                JOIN RECEIVE_MT M ON D.RCV_NO = M.RCV_NO
                JOIN ORDER_ST_MT S ON D.STYLE_NO = S.STYLE_NO AND D.ORDER_NO = S.ORDER_NO AND S.SHIPPED_STATUS = 'I'
                WHERE D.ORDER_NO IN ({order_no_str}) 
                AND m.REPROCESS='N' 
                AND d.ITEM_CODE IN (select item_code from item_mt where item_group = 'FABRIC') 
                AND TRUNC(M.RCV_DATE) <= TO_DATE('{current_date}', 'YYYY-MM-DD')
                GROUP BY M.RCV_NO, M.RCV_DATE, M.VENDOR_CODE, D.STYLE_NO, D.ORDER_NO, D.PO_NO, D.ITEM_CODE
            """
            cursor.execute(oracle)
            receiving_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

            cursor.close()
            

        # ---------------------- Prepare mail_data per buyer -----------
        buyer_data_map = defaultdict(list)

        for row in planned_data:
            total_rcv_qty = sum(
                float(item['RCV_QTY']) for item in receiving_data
                if row['STYLE_NO'] == item['STYLE_NO'] and row['ORDER_NO'] == item['ORDER_NO'] and row['ITEM_CODE'] == item['ITEM_CODE']
            )
            bal_qty = row['PLAN_QTY'] - total_rcv_qty if total_rcv_qty else row['PLAN_QTY']
            
            if bal_qty < 0:
                continue
            
            buyer_data_map[row['BUYER_CODE']].append({
                'IS_PROCESS': 'Process' if row['IS_PROCESS'] == 'P' else 'Greige',
                'STYLE_NO': row['STYLE_NO'],
                'ORDER_NO': row['ORDER_NO'],
                'ITEM_CODE': row['ITEM_CODE'],
                'Till_Date': row['PLAN_DATE'],
                'PLAN_QTY': row['PLAN_QTY'],
                'RCV_QTY': total_rcv_qty,
                'Bal_Qty': bal_qty,
                'each_buyer_name': row['BUYER_NAME'],
            })
        
        
        
        # --------------------- final data including email to send the mail --------------------
        email_data_map  = defaultdict(lambda: defaultdict(list))
        
        for buyer_code, details in buyer_data_map.items():
            # print('details',details)
            for item in mail_data:
                if buyer_code == item['App_Buyer_Code']:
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
                            # email_data_map[email][buyer_code].append(details)
                            email_data_map[email][buyer_code].extend(details)
                            
                            
        # ------------ sending the mail ---------------
        for email, details in email_data_map.items():
            
            recipient = email
            
            email_subject = "Fabric TNA Plan Vs Actual Status"
            
            email_body = render_to_string("base/mail_templates/pending_fab_rcv.html", {
                'buyers': dict(details),
                'today': current_date,
                'recipient': email,
                'title': 'Fabric Receiving Summary',
                'thead' : ['Process', 'Style No', 'Order No', 'Item Code', 'Plan Date', 'Plan Qty', 'Rcv. Qty', 'Bal. Qty']
                 
            })
            
            # if recipient in ['sonal@ishman.net', 'erpimp@ishman.net']:
            send_mail(
                email_subject,
                "",
                settings.EMAIL_HOST_USER,
                [recipient],
                # ['developer1@ishman.net'],
                html_message = email_body,
                fail_silently=True,
            )
            
            self.stdout.write(self.style.SUCCESS(
                f"Mails sent to: {recipient} for Buyer(s): {', '.join(details.keys())}"
            ))