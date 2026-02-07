from django.db import connection, connections
from datetime import date, timedelta
from collections import defaultdict
from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings
from django.core.management.base import BaseCommand
from Database.models import *

class Command(BaseCommand):
    
    def handle(self, *args, **kwargs):
        
        # today = date.today()
        # if today.weekday() == 0: # Monday
        #     filter_date = today - timedelta(2)
        # else:
        #     filter_date = today - timedelta(1)
            
        is_holiday = Holiday.objects.values('hoilday_date')
        holiday_dates_list = [row['hoilday_date'] for row in is_holiday]
        
        today = date.today() - timedelta(1)
        filter_date = today
        
        # Keep going back while it's a holiday or Sunday
        while filter_date in holiday_dates_list or filter_date.weekday() == 6:
            filter_date -= timedelta(days=1)
            
        with connection.cursor() as cursor:
            
            sql_handover = """ Select B.BUYER_NAME, P.Style_No, P.Order_No, P.Order_Date, MIN(P.File_Handover_Date) as Handover_Date, P.Planning_Unit, U.Unit_Name, trim(P.Buyer_Name) as Buyer_Code from PPC_ALLOCATE P
                                    JOIN appsdata.dbo.order_st_mt O on P.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS = O.STYLE_NO and P.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS = O.ORDER_NO and O.SHIPPED_STATUS = 'I'
                                    JOIN Unit U on P.Planning_Unit = U.Unit_Code
                                    JOIN Buyer_Mt B ON P.Buyer_Name = B.App_Buyer_Code
                                    where File_Handover_Date is not null and Planning_Unit <> ''
                                    Group by  P.Style_No, P.Order_No, P.Planning_Unit, U.Unit_Name, P.Buyer_Name, P.Order_Date, B.BUYER_NAME """
                                
            cursor.execute(sql_handover)
            handover_data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            buyer_code_list = tuple(row['Buyer_Code'] for row in handover_data)
            buyer_code_str = ', '.join(f"'{buyer}'" for buyer in buyer_code_list)
            
            unit_name_list = tuple(row['Unit_Name'] for row in handover_data)
            unit_name_str = ', '.join(f"'{unit}'" for unit in unit_name_list)
                
            # ---------- [ For Merchant Mail ] ---------------------------------
            sql_mail = f""" SELECT App_Buyer_Code, Mail_To, Mail_CC, Fabric_Head_Mail FROM Mails_Mt 
                                WHERE App_Buyer_Code IN ({buyer_code_str}) and Status = 1 """
            cursor.execute(sql_mail)
            mail_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            # ---------- [ For Factory GM Mail ] ---------------------------------
            sql_unit_mail = f""" Select UNIT_NAME, GM_MAIL, PPM_MAIL_TO from UNIT_MAILS_MT WHERE UNIT_NAME IN ({unit_name_str}) AND UNIT_STATUS = 1 """
            cursor.execute(sql_unit_mail)
            unit_mail_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]  
            
            cursor.close()
            
        order_no = tuple(row['Order_No'] for row in handover_data)
        order_no_str = ', '.join(f"'{order}'" for order in order_no)
        

        with connections['ORACLE'].cursor() as cursor:
            
            sql_qty = f""" Select SUM(ADJ_QUANTITY) AS Order_Qty, ORDER_NO, STYLE_NO from ORDER_DT where ORDER_NO IN ({order_no_str}) GROUP BY ORDER_NO, STYLE_NO """
            cursor.execute(sql_qty)
            order_qty = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]

            sql_cutting = f""" SELECT TRIM(s.BUYER_CODE) as BUYER_CODE, S.STYLE_NO, S.ORDER_NO
                            ,(SELECT NVL(SUM(D.QTY),0) FROM ACTCUT_MT C JOIN ACTCUT_DT D ON C.ACTCUT_NO = D.ACTCUT_NO WHERE C.ORDER_NO=S.ORDER_NO AND TRUNC(c.ACTCUT_DATE)='{filter_date}') AS TODAY_QTY
                            ,NVL(SUM(D.QTY),0) TOTAL_TILL_QTY,'CUTTING' AS PROCESS
                            ,'' AS TYPE
                            ,U_ID ,'1' AS SNO 
                            FROM order_St_mt s 
                            left join ACTCUT_MT  C on C.ORDER_NO = s.order_no
                            left JOIN ACTCUT_DT D ON C.ACTCUT_NO = D.ACTCUT_NO

                            WHERE S.Order_No IN ({order_no_str}) --TRUNC(c.ACTCUT_DATE)>='01-JUL-25' AND c.ACTCUT_DATE<='31-JUL-25'
                            --AND C.STYLE_NO='800788KP HUG'
                            AND s.shipped_status='I'
                            GROUP BY S.STYLE_NO,S.ORDER_NO,U_ID, s.BUYER_CODE """
            cursor.execute(sql_cutting)
            cutting_data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
            sql_2 = f""" SELECT TRIM(s.BUYER_CODE) as BUYER_CODE, S.STYLE_NO, S.ORDER_NO, SUM(p.TOTAL_QTY) AS TILL_DATE
                            ,(SELECT NVL(SUM(R.TOTAL_QTY),0) FROM PRODUCTION_RECEIPT_MT R WHERE R.RCV_DATE='{filter_date}' AND 
                            R.ORDER_NO = S.ORDER_NO AND P.RCV_TYPE='F' AND P.PROCESS = R.PROCESS) AS TODAY_RCV_QTY
                            ,p.process AS PROCESS
                            ,DECODE(RCV_TYPE,'F' ,'FRESH','R','REJECT','T','RETURN','A','ALTER') TYPE
                            ,u_id,'2' AS SNO 
                            FROM PRODUCTION_RECEIPT_MT  p 
                            join order_St_mt s on p.ORDER_NO = s.order_no and s.SHIPPED_STATUS = 'I'
                            WHERE S.Order_No IN ({order_no_str}) -- p.RCV_DATE>='01-JUL-25' 
                            AND p.RCV_TYPE='F' AND S.SHIPPED_STATUS='I' AND p.Process IN ('FABRICATION', 'STITCHING', 'PACKING')
                            GROUP BY s.BUYER_CODE,S.STYLE_NO,S.ORDER_NO,p.PROCESS,p.RCV_TYPE,p.U_ID """
            
            cursor.execute(sql_2)
            data_2 = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]

            
            sql_finishing = f""" SELECT TRIM(s.BUYER_CODE) as BUYER_CODE, S.STYLE_NO, S.ORDER_NO, SUM(f.TOTAL_QTY) AS TILL_DATE
                                ,(SELECT SUM(R.TOTAL_QTY) FROM FINISHING_RECEIPT_MT R WHERE R.RCV_DATE = '{filter_date}' AND R.ORDER_NO=S.ORDER_NO AND R.RCV_TYPE='F') AS TODAY_RCV_QTY
                                ,'FINISHING' as PROCESS
                                ,DECODE(RCV_TYPE,'F' ,'FRESH','R','REJECT','T','RETURN','A','ALTER') TYPE
                                ,u_id,'3' AS SNO 
                                FROM FINISHING_RECEIPT_MT f
                                join order_St_mt s on f.ORDER_NO = s.order_no and s.SHIPPED_STATUS = 'I'
                                WHERE s.ORDER_NO IN ({order_no_str}) --- f.RCV_DATE>='01-JUL-25'
                                GROUP BY s.BUYER_CODE, S.STYLE_NO, S.ORDER_NO, f.RCV_TYPE, f.U_ID """
                                
            cursor.execute(sql_finishing)
            finishing_data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
        
        for row in handover_data:
            
            for qty in order_qty:
                if row['Style_No'] == qty['STYLE_NO'] and row['Order_No'] == qty['ORDER_NO']:
                    row['ORDER_QTY'] = qty['ORDER_QTY']
            
            for cut in cutting_data:
                if row['Style_No'] == cut['STYLE_NO'] and row['Order_No'] == cut['ORDER_NO'] and row['Buyer_Code'] == cut['BUYER_CODE']:
                    
                    row['TODAY_CUTTING'] = cut['TODAY_QTY']
                    row['TOTAL_CUTTING'] = cut['TOTAL_TILL_QTY']
                    # row['CUTTING'] = cut['PROCESS']
                    
                    
            for val in data_2:
                if row['Style_No'] == val['STYLE_NO'] and row['Order_No'] == val['ORDER_NO'] and row['Buyer_Code'] == val['BUYER_CODE']:
                    
                    row[f'TODAY_{val["PROCESS"]}'] = val['TODAY_RCV_QTY']
                    row[f'TOTAL_{val["PROCESS"]}'] = val['TILL_DATE']
                    # row['FABRICATION'] = val['PROCESS']
                    
                    
            for item in finishing_data:
                if row['Style_No'] == item['STYLE_NO'] and row['Order_No'] == item['ORDER_NO'] and row['Buyer_Code'] == item['BUYER_CODE']:
                    
                    row['TODAY_FINISHING'] = item['TODAY_RCV_QTY']
                    row['TOTAL_FINISHING'] = item['TILL_DATE']
                    row['FINISHING'] = item['PROCESS']
                    

        summary_brief = []
        
        for row in handover_data:
            is_exists = False
            for val in summary_brief:
                if row['Unit_Name'] == val['Unit_Name']:
                    is_exists = True
                    val['TOTAL_CUTTING'] += row.get('TOTAL_CUTTING') or 0
                    val['TODAY_CUTTING'] += row.get('TODAY_CUTTING') or 0
                    val['TODAY_FABRICATION'] += row.get('TODAY_FABRICATION') or 0
                    val['TOTAL_FABRICATION'] += row.get('TOTAL_FABRICATION') or 0
                    val['TOTAL_FINISHING'] += row.get('TOTAL_FINISHING') or 0
                    val['TODAY_FINISHING'] += row.get('TODAY_FINISHING') or 0
                    val['TOTAL_PACKING'] += row.get('TOTAL_PACKING') or 0
                    val['TODAY_PACKING'] += row.get('TODAY_PACKING') or 0
                    
            if not is_exists:
                summary_brief.append({
                    'Unit_Name': row.get('Unit_Name'),
                    'TOTAL_CUTTING': row.get('TOTAL_CUTTING') or 0,
                    'TODAY_CUTTING': row.get('TODAY_CUTTING') or 0,
                    'TODAY_FABRICATION': row.get('TODAY_FABRICATION') or 0,
                    'TOTAL_FABRICATION': row.get('TOTAL_FABRICATION') or 0,
                    'TOTAL_FINISHING': row.get('TOTAL_FINISHING') or 0,
                    'TODAY_FINISHING': row.get('TODAY_FINISHING') or 0,
                    'TOTAL_PACKING': row.get('TOTAL_PACKING') or 0,
                    'TODAY_PACKING': row.get('TODAY_PACKING') or 0,
                })
                
                
                
        # unit_brief = []
        
        # for row in handover_data:
        #     is_exists = False
        #     for val in unit_brief:
        #         for item in unit_mail_data:
                    
        #             if item['UNIT_NAME'] == row['Unit_Name']:
        #                 is_exists = True
        #                     val['TOTAL_CUTTING'] += row.get('TOTAL_CUTTING') or 0
        #                     val['TODAY_CUTTING'] += row.get('TODAY_CUTTING') or 0
        #                     val['TODAY_FABRICATION'] += row.get('TODAY_FABRICATION') or 0
        #                     val['TOTAL_FABRICATION'] += row.get('TOTAL_FABRICATION') or 0
        #                     val['TOTAL_FINISHING'] += row.get('TOTAL_FINISHING') or 0
        #                     val['TODAY_FINISHING'] += row.get('TODAY_FINISHING') or 0
        #     if not is_exists:
        #         summary_brief.append({
        #             'Unit_Name': row.get('Unit_Name'),
        #             'TOTAL_CUTTING': row.get('TOTAL_CUTTING') or 0,
        #             'TODAY_CUTTING': row.get('TODAY_CUTTING') or 0,
        #             'TODAY_FABRICATION': row.get('TODAY_FABRICATION') or 0,
        #             'TOTAL_FABRICATION': row.get('TOTAL_FABRICATION') or 0,
        #             'TOTAL_FINISHING': row.get('TOTAL_FINISHING') or 0,
        #             'TODAY_FINISHING': row.get('TODAY_FINISHING') or 0,
        #             'TOTAL_PACKING': row.get('TOTAL_PACKING') or 0,
        #             'TODAY_PACKING': row.get('TODAY_PACKING') or 0,
        #         })

        # merchant_data = {}

        # for row in handover_data:
        #     unit = row['Unit_Name']
        #     buyer = row['Buyer_Code']

        #     # Create the unit key if it doesn't exist
        #     if unit not in merchant_data:
        #         merchant_data[unit] = {}

        #     # Create the buyer key if it doesn't exist
        #     if buyer not in merchant_data[unit]:
        #         merchant_data[unit][buyer] = []

        #     # Append the row data to the appropriate list
        #     merchant_data[unit][buyer].append({
        #         'Style_No': row['Style_No'], 
        #         'Order_No': row['Order_No'],
        #         'Order_Date': row['Order_Date'],
        #         'TODAY_CUTTING': row.get('TODAY_CUTTING', 0),
        #         'TOTAL_CUTTING': row.get('TOTAL_CUTTING', 0), 
        #         'TODAY_FABRICATION': row.get('TODAY_FABRICATION', 0),
        #         'TOTAL_FABRICATION': row.get('TOTAL_FABRICATION', 0),
        #         'One': 0,
        #         'two': 0,
        #         'three': 0,
        #     })

        merchant_data = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
        unit_data = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
        
        for row in handover_data:
            
            for item in unit_mail_data:
                if row['Unit_Name'] == item['UNIT_NAME']:
                    
                    unit_mails = []
                    if item['GM_MAIL']:
                        unit_mails += [e.strip() for e in item['GM_MAIL'].split(',')]
                    if item['PPM_MAIL_TO']:
                        unit_mails += [e.strip() for e in item['PPM_MAIL_TO'].split(',')]
                        
                    unique_unit_Email = set(filter(None, unit_mails))
                    
                    for e in unique_unit_Email:
                        unit_data[e][row['Unit_Name']][row['BUYER_NAME']].append({
                            'Style_No': row['Style_No'], 
                            'Order_No': row['Order_No'],
                            'Order_Date': row['Order_Date'],
                            'ORDER_QTY': row['ORDER_QTY'],
                            'TODAY_CUTTING': row.get('TODAY_CUTTING', 0),
                            'TOTAL_CUTTING': row.get('TOTAL_CUTTING', 0), 
                            'TODAY_FABRICATION': row.get('TODAY_FABRICATION', 0),
                            'TOTAL_FABRICATION': row.get('TOTAL_FABRICATION', 0),
                            'TOTAL_FINISHING': row.get('TOTAL_FINISHING',0),
                            'TODAY_FINISHING': row.get('TODAY_FINISHING',0),
                            'TOTAL_PACKING': row.get('TOTAL_PACKING',0),
                            'TODAY_PACKING': row.get('TODAY_PACKING',0), 
                            # 'One': 0,
                            # 'two': 0,
                            # 'three': 0,     
                        })
            
            for val in mail_data:
                if row['Buyer_Code'] == val['App_Buyer_Code']:
                    
                    # Collect and clean all email addresses
                    emails = []
                    if val['Mail_To']:
                        emails += [e.strip() for e in val['Mail_To'].split(',')]
                    if val['Mail_CC']:
                        emails += [e.strip() for e in val['Mail_CC'].split(',')]

                    # Remove empty and duplicate emails
                    unique_emails = set(filter(None, emails))
                    
                    for email in unique_emails:
                        merchant_data[email][row['Unit_Name']][row['BUYER_NAME']].append({
                            'Style_No': row['Style_No'], 
                            'Order_No': row['Order_No'],
                            'Order_Date': row['Order_Date'],
                            'ORDER_QTY': row['ORDER_QTY'],
                            'TODAY_CUTTING': row.get('TODAY_CUTTING', 0),
                            'TOTAL_CUTTING': row.get('TOTAL_CUTTING', 0), 
                            'TODAY_FABRICATION': row.get('TODAY_FABRICATION', 0),
                            'TOTAL_FABRICATION': row.get('TOTAL_FABRICATION', 0),
                            'TOTAL_FINISHING': row.get('TOTAL_FINISHING',0),
                            'TODAY_FINISHING': row.get('TODAY_FINISHING',0),
                            'TOTAL_PACKING': row.get('TOTAL_PACKING',0),
                            'TODAY_PACKING': row.get('TODAY_PACKING',0), 
                            # 'One': 0,
                            # 'two': 0,
                            # 'three': 0,     
                        })
                        
        # print(summary_brief)                
        for email, details in merchant_data.items():
            
            recipient = email
            email_subject =  f"DPR - {filter_date.strftime('%d-%b-%y')}"
                
            email_body = render_to_string('base/mail_templates/dpr_mail.html',{'email_data': dict(details), 'brief_data': summary_brief, 'recipient': email, 'recepient_desg': 'Merchant' })
            # if email == 'ishan@ishman.net': 
            send_mail(
                email_subject,
                "",
                settings.EMAIL_HOST_USER,
                [recipient],
                # ['developer1@ishman.net'],
                html_message = email_body,
                fail_silently=True,
            )
            self.stdout.write(self.style.SUCCESS(f'Mail Sent Successfully Merchant : {email}'))
            # print('mail sent succesfully for merchant : ', email)
            
        for email, details in unit_data.items():
            
            recipient = email
            email_subject =  f"DPR - {filter_date.strftime('%d-%b-%y')}"
                
            email_body = render_to_string('base/mail_templates/dpr_mail.html',{'email_data': dict(details), 'brief_data': summary_brief, 'recepient_desg': 'Factory_GM', 'recipient': email, 'unit_rights': unit_mail_data  })
            # if email == 'ishan@ishman.net': 
            send_mail(
                email_subject,
                "",
                settings.EMAIL_HOST_USER,
                [recipient],
                # ['developer1@ishman.net'],
                html_message = email_body,
                fail_silently=True,
            )
            # print('Unit mail sent : ', email)
            self.stdout.write(self.style.SUCCESS(f'Mail Sent Successfully Unit : {email}'))
                
        # print('merchant_data ', merchant_data)
                

        # unit_summary = {}

        # for row in handover_data:
        #     unit = row.get('Unit_Name')
        #     if unit not in unit_summary:
        #         unit_summary[unit] = {
        #             'Unit_Name': unit,
        #             'TOTAL_CUTTING': row.get('TOTAL_CUTTING', 0),
        #             'TODAY_CUTTING': row.get('TODAY_CUTTING', 0),
        #             'TOTAL_FABRICATION': row.get('TOTAL_FABRICATION', 0),
        #             'TODAY_FABRICATION': row.get('TODAY_FABRICATION', 0),
        #             'One': 0,
        #             'two': 0,
        #             'three': 0,
        #         }
        #     else:
        #         unit_summary[unit]['TOTAL_CUTTING'] += row.get('TOTAL_CUTTING', 0)
        #         unit_summary[unit]['TODAY_CUTTING'] += row.get('TODAY_CUTTING', 0)
        #         unit_summary[unit]['TOTAL_FABRICATION'] += row.get('TOTAL_FABRICATION', 0)
        #         unit_summary[unit]['TODAY_FABRICATION'] += row.get('TODAY_FABRICATION', 0)

        # summary_data = list(unit_summary.values())
                    
        # print(summary_data)
            
            

