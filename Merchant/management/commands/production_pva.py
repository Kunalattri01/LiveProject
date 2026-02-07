from collections import defaultdict
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.core.management.base import BaseCommand
from django.conf import settings
from django.db import connection, connections
from datetime import date, timedelta
from django.conf import settings
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    
    help = """ Delay Production Plan Vs Actual Reminder  """
    
    def handle(self, *args, **options):
    
        current_date = date.today() - timedelta(1)

        merchant_data_map  = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
        gm_data_map  = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
        
        with connection.cursor() as cursor:
            
            sql_plan = """  
                            Select mt.Buyer_Code, B.Buyer_Name, mt.Style_No, mt.Order_No, dt.Process_Name, SUM(dt.Plan_Qty) as Till_Now_Plan, 
                            mt.Unit_Name as Unit_Code, U.UNIT_NAME, MAX(dt.Plan_Date) AS Plan_Date
                            ,(Select Min(Plan_Delivery_Date) as Plan_Delivery_Date from PPC_ALLOCATE where Order_No = mt.Order_No and Style_No =  mt.Style_No and TRIM(Buyer_Name) = TRIM(mt.Buyer_Code)) as Delv_Date
                            from Production_TNA_Mt mt 
                            join Production_TNA_Dt dt on mt.Tna_Id = dt.Tna_Id
                            JOIN BUYER_MT B ON mt.Buyer_Code = B.App_Buyer_Code
                            JOIN Unit U ON mt.Unit_Name = U.Unit_Code
                            --join ProcessType P On dt.Process_Name = P.Process_Type_Name and P.Process_Type = 'PRODUCTION' and Active = 1
                            join appsdata.dbo.order_st_mt O on mt.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS = O.STYLE_NO 
                                                            and mt.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS = O.ORDER_NO 
                                                            and mt.Buyer_Code COLLATE SQL_Latin1_General_CP1_CI_AS = O.BUYER_CODE and O.SHIPPED_STATUS = 'I'
                            where dt.Plan_Date  <= %s
                            Group by mt.Buyer_Code, mt.Style_No, mt.Order_No, dt.Process_Name, mt.Unit_Name, B.Buyer_Name, U.UNIT_NAME
                            Order By  mt.Order_No, dt.Process_Name
                        """
            
            cursor.execute(sql_plan, (current_date, ))                    
            plan_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            order_no_list = tuple(row['Order_No'] for row in plan_data)
            order_no_str = ', '.join(f"'{o}'" for o in order_no_list)
            
            style_no_list = tuple(row['Style_No'] for row in plan_data)
            style_no_str = ', '.join(f"'{s}'" for s in style_no_list)
            
            cursor.close()
            
            with connections['ORACLE'].cursor() as cursor:
            
                sql_till_cutting = f""" SELECT * FROM (
                                    SELECT C.STYLE_NO,C.ORDER_NO,SUM(QTY) TOTAL_QTY,'CUTTING' AS PROCESS
                                    ,'' AS TYPE
                                    ,U_ID ,'1' AS SNO FROM ACTCUT_MT  C
                                    JOIN ACTCUT_DT D ON C.ACTCUT_NO=D.ACTCUT_NO
                                    WHERE --- TRUNC(ACTCUT_DATE)>='01-JUL-25' AND ACTCUT_DATE<='31-JUL-25' AND
                                    C.STYLE_NO IN ({style_no_str}) AND C.ORDER_NO IN ({order_no_str})
                                    GROUP BY C.STYLE_NO,C.ORDER_NO,U_ID

                                    UNION

                                    SELECT STYLE_NO,ORDER_NO,SUM(TOTAL_QTY), process AS PROCESS
                                    ,DECODE(RCV_TYPE,'F' ,'FRESH','R','REJECT','T','RETURN','A','ALTER') TYPE
                                    ,u_id,'2' AS SNO FROM PRODUCTION_RECEIPT_MT WHERE  STYLE_NO IN ({style_no_str}) AND ORDER_NO IN ({order_no_str}) AND RCV_TYPE='F'
                                    GROUP BY STYLE_NO,ORDER_NO,PROCESS,RCV_TYPE,U_ID

                                    union
                                    SELECT STYLE_NO,ORDER_NO,SUM(TOTAL_QTY),'FINISHING_RECEIVE' as process
                                    ,DECODE(RCV_TYPE,'F' ,'FRESH','R','REJECT','T','RETURN','A','ALTER') TYPE
                                    ,u_id,'3' AS SNO FROM FINISHING_RECEIPT_MT WHERE STYLE_NO IN ({style_no_str}) AND ORDER_NO IN ({order_no_str})
                                    GROUP BY STYLE_NO,ORDER_NO,RCV_TYPE,U_ID
                                    ) AAA 
                                    ORDER BY  SNO,STYLE_NO,ORDER_NO """
                                    
                cursor.execute(sql_till_cutting)
                till_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                
                cursor.close()
                
        result = []

        # Track matched combinations to avoid duplicates
        matched_keys = set()

        # Lookup for Buyer_Name and UNIT_NAME from plan_data
        buyername_lookup = {
            (row['Style_No'], row['Order_No']): row['Buyer_Name']
            for row in plan_data
        }
        
        buyercode_lookup = {
            (row['Style_No'], row['Order_No']): row['Buyer_Code']
            for row in plan_data
        }

        unit_lookup = {
            (row['Style_No'], row['Order_No']): row.get('UNIT_NAME', 'N/A')
            for row in plan_data
        }
        
        delv_lookup = {
            (row['Style_No'], row['Order_No']): row.get('Delv_Date', 'N/A')
            for row in plan_data
        }

        # Step 1: Loop through plan_data and match with till_data
        for plan in plan_data:
            matched = False
            for actual in till_data:
                if (plan['Style_No'] == actual['STYLE_NO'] and
                    plan['Order_No'] == actual['ORDER_NO'] and
                    plan['Process_Name'] == actual['PROCESS']):
                    
                    matched = True
                    matched_keys.add((actual['STYLE_NO'], actual['ORDER_NO'], actual['PROCESS']))
                    
                    # if plan['Till_Now_Plan'] > actual['TOTAL_QTY']:
                    result.append({
                        'Process': plan['Process_Name'],
                        'Buyer_Name': plan['Buyer_Name'],
                        'Buyer_Code': plan['Buyer_Code'],
                        'UNIT_NAME': plan.get('UNIT_NAME', 'N/A'),
                        'Style_No': plan['Style_No'],
                        'Order_No': plan['Order_No'],
                        'Plan_Date': plan['Plan_Date'],
                        'Plan_Qty': plan['Till_Now_Plan'],
                        'Actual_Qty': actual['TOTAL_QTY'],
                        'Balance_Qty': actual['TOTAL_QTY'] - plan['Till_Now_Plan'],
                        'Delv_Date': plan['Delv_Date'],
                    })
                    break
            
            if not matched:
                # Plan exists, but no actual data
                result.append({
                    'Process': plan['Process_Name'],
                    'Buyer_Name': plan['Buyer_Name'],
                    'Buyer_Code': plan['Buyer_Code'],
                    'UNIT_NAME': plan.get('UNIT_NAME', 'N/A'),
                    'Style_No': plan['Style_No'],
                    'Order_No': plan['Order_No'],
                    'Plan_Date': plan['Plan_Date'],
                    'Plan_Qty': plan['Till_Now_Plan'],
                    'Actual_Qty': 0,
                    'Balance_Qty':  - plan['Till_Now_Plan'],
                    'Delv_Date': plan['Delv_Date'],
                })

        # Step 2: Loop through till_data to find unmatched actuals
        for actual in till_data:
            key = (actual['STYLE_NO'], actual['ORDER_NO'], actual['PROCESS'])
            if key not in matched_keys:
                buyer_code = buyercode_lookup.get((actual['STYLE_NO'], actual['ORDER_NO']), 'N/A')
                buyer_name = buyername_lookup.get((actual['STYLE_NO'], actual['ORDER_NO']), 'N/A')
                unit_name = unit_lookup.get((actual['STYLE_NO'], actual['ORDER_NO']), 'N/A')
                delv_date = delv_lookup.get((actual['STYLE_NO'], actual['ORDER_NO']), 'N/A')

                result.append({
                    'Process': actual['PROCESS'],
                    'Buyer_Name': buyer_name,
                    'Buyer_Code': buyer_code,
                    'UNIT_NAME': unit_name,
                    'Style_No': actual['STYLE_NO'],
                    'Order_No': actual['ORDER_NO'],
                    'Plan_Date': '',
                    'Plan_Qty': 0,
                    'Actual_Qty': actual['TOTAL_QTY'],
                    'Balance_Qty': actual['TOTAL_QTY'],
                    'Delv_Date': delv_date,
                })
                        
        # print('result : ', result)
        
        with connection.cursor() as cursor:
        
            for row in result:
                
                sql_mails = """ SELECT App_Buyer_Code, Mail_To, Mail_CC FROM Mails_Mt WHERE Status = 1 AND APP_BUYER_CODE = %s """
                cursor.execute(sql_mails, (row['Buyer_Code'], ))
                mails_data = [{cursor.description[i][0]: value for i, value in enumerate(row)}for row in cursor.fetchall()]
                
                if not mails_data:
                    continue

                mail_to_list = [e.strip() for e in (mails_data[0].get('Mail_To') or '').split(',') if e.strip()]
                mail_cc_list = [e.strip() for e in (mails_data[0].get('Mail_CC') or '').split(',') if e.strip()]
                all_recipients = set(mail_to_list + mail_cc_list)

                for email in all_recipients:
                    merchant_data_map[email][row['UNIT_NAME']][row['Style_No']].append({
                        'Process': row['Process'],
                        'UNIT_NAME': row['UNIT_NAME'],
                        # 'Buyer_Code': row['Buyer_Code'],
                        # 'Style_No': str(row['Style_No']),
                        'Order_No': row['Order_No'],
                        'Plan_Date': row['Plan_Date'],
                        'Plan_Qty': row['Plan_Qty'],
                        'Actual_Qty': row['Actual_Qty'],
                        'Balance_Qty': row['Balance_Qty'],
                        'Delv_Date': row['Delv_Date'],
                        'Actual_perc': (row['Actual_Qty'] / row['Plan_Qty']) * 100,
                    })
                    
                    
                    
                sql_unit_mail = """ Select UNIT_NAME, GM_MAIL, PPM_MAIL_TO from UNIT_MAILS_MT WHERE UNIT_NAME = %s AND UNIT_STATUS = 1 """
                cursor.execute(sql_unit_mail, (row['UNIT_NAME'], ))
                unit_mail_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                
                if not unit_mail_data:
                    continue
                
                gm_mail_list = [e.strip() for e in (unit_mail_data[0].get('GM_MAIL') or '').split(',') if e.strip()]
                ppm_mail_list = [e.strip() for e in (unit_mail_data[0].get('PPM_MAIL_TO') or '').split(',') if e.strip()]
                all_GM_recipients = set(gm_mail_list + ppm_mail_list)
                
                for email in all_GM_recipients:
                    
                    gm_data_map[email][row['Buyer_Name']][row['Style_No']].append({
                        'Process': row['Process'],
                        'UNIT_NAME': row['UNIT_NAME'],
                        # 'Buyer_Code': row['Buyer_Code'],
                        # 'Style_No': str(row['Style_No']),
                        'Order_No': row['Order_No'],
                        'Plan_Date': row['Plan_Date'],
                        'Plan_Qty': row['Plan_Qty'],
                        'Actual_Qty': row['Actual_Qty'],
                        'Balance_Qty': row['Balance_Qty'],
                        'Delv_Date': row['Delv_Date'],
                        'Actual_perc': (row['Actual_Qty'] / row['Plan_Qty']) * 100,
                    })
                    
            cursor.close()

            
        email_subject = " Production TNA Plan Vs Actual "
        
        for email, details in merchant_data_map.items():
            
            recipient = email
            
            email_body = render_to_string("base/mail_templates/pending_prod_pva.html", {
                'buyers': dict(details),
                'today': current_date,
                'title': 'Production Tna Plan Vs Actual Summary',
                'thead': ['Process', 'Unit Name', 'Order No', 'Plan Date (Until Yesterday)', 'Plan Qty', 'Actual Qty', 'Bal. Qty', 'Actual %', 'Delv Date'],
                'recipient': email,
            })
            
            send_mail(
                email_subject,
                "",
                settings.EMAIL_HOST_USER,
                [recipient],
                html_message = email_body,
                fail_silently=True,
            )
            
            self.stdout.write(self.style.SUCCESS(
                f"Merchant Mails sent to: {recipient} for Buyer(s): {', '.join(details.keys())}"
            ))   
            
        for email, details in gm_data_map.items():
            
            recipient = email
            
            email_body = render_to_string("base/mail_templates/pending_prod_pva.html", {
                'buyers': dict(details),
                'today': current_date,
                'title': 'Production Tna Plan Vs Actual Summary',
                'thead': ['Process', 'Unit Name', 'Order No', 'Last Plan Date', 'Plan Qty', 'Actual Qty', 'Bal. Qty', 'Actual %', 'Delv Date'],
                'recipient': email,
            })
            
            send_mail(
                email_subject,
                "",
                settings.EMAIL_HOST_USER,
                [recipient],
                html_message = email_body,
                fail_silently=True,
            )
            
            self.stdout.write(self.style.SUCCESS(
                f"GM Mails sent to: {recipient} for Buyer(s): {', '.join(details.keys())}"
            ))