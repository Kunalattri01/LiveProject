from django.shortcuts import render, redirect
from django.views import View
from django.db import connection, connections
from datetime import datetime, date, timedelta
from decimal import Decimal
from Database.models import *

class NewDesignReportView(View):
    def get(self, request):
        
        Start_Date = request.GET.get('from_date') or datetime.now().date() - timedelta(30)
        End_Date = request.GET.get('to_date') or datetime.now().date()

        current_date = date.today().strftime('%d-%b-%y')
        
        buyer_code = GlobalPermissions.objects.filter(perm_type = 'Buyer',deleted = False,user_id = request.session['userid']).values_list('buyer_code',flat=True)        
        buyer_code_str = ", ".join(f"'{b}'" for b in buyer_code)
        print(buyer_code_str)
        
        # ------------------------- [ Thead for all reports ] ---------------------------
        common_thead = ['TOTAL STYLES', 'DELETED STYLES', 'SELECTED STYLES', 'DUE IN 48 Hrs', 'READY TARGET NOT MEET', 
                'DELAYED COURIER', 'READY NOT COURIERED', 'COURIERED STYLES', 'CANT POSSIBLE ON TIME']
        
        main_thead = ['BUYER NAME'] + common_thead
        second_thead = ['DESIGNER NAME', 'BUYER NAME'] + common_thead
        third_thead = ['MERCHANT NAME', 'BUYER NAME'] + common_thead
        
        
        # ------------------- [ For Designers Name ] -----------------------------
        with connections['PAYROLL'].cursor() as cursor:
            
            sql = f"""Select * From employee Where des_code IN(26,121,128,131,29,2,110)""" # mention the designation code of designers don't forget to do this
            cursor.execute(sql)
            emp_data = [{cursor.description[i][0]: (value.strip() if isinstance(value, str) else value) for i, value in enumerate(row)} for row in cursor.fetchall()]
            cursor.close()

        # ------------------- [ For MAIN DATA ] -----------------------------
        with connection.cursor() as cursor:
            
            # ------------------------ [ Primary Report ] --------------------
            sql = """ EXEC DESIGN_REPORT @Flag = %s, @Start_Date = %s, @End_Date = %s  """
            cursor.execute(sql, ('BuyerWise', Start_Date, End_Date))
            default_report = [{cursor.description[i][0]: value for i, value in enumerate(row)}for row in cursor.fetchall()]
            
            
            # ------------------------ [ Secondary Report ] --------------------
            sql = """ EXEC DESIGN_REPORT @Flag = %s, @Start_Date = %s, @End_Date = %s  """
            cursor.execute(sql, ('DesignerWise', Start_Date, End_Date))
            raw_designer = [{cursor.description[i][0]: value for i, value in enumerate(row)}for row in cursor.fetchall()]
            
            
            # ------------------------ [ Tertiary Report ] --------------------
            sql = """ EXEC DESIGN_REPORT @Flag = %s, @Start_Date = %s, @End_Date = %s  """
            cursor.execute(sql, ('MerchantWise', Start_Date, End_Date))
            raw_merchant = [{cursor.description[i][0]: value for i, value in enumerate(row)}for row in cursor.fetchall()]
            
            cursor.close()

        # --------------------------- [ Show Grand Total for each in the Primary Report ] ---------------------
        default_report = [row for row in default_report if row['Buyer_Code'] in buyer_code_str]
        
        grand_totals = {}  
        # Create an empty total row
        total_row = {
            'Buyer_Code': '',
            'Buyer_Name': 'Grand Total'
        }

        # Initialize all numeric totals to 0 using keys from the first row
        for key in default_report[0].keys():
            if isinstance(default_report[0][key], (int, float)):
                total_row[key] = 0

        # Add up numeric values from each row
        for row in default_report:
            for key in total_row:
                if key in row and isinstance(row[key], (int, float)):
                    total_row[key] += row[key]

        # Append the grand total row
        default_report.append(total_row)
        
        
        # ---------------------------- [ Secondary Report Data format ] -------------------------
        designer_report = {}
        
        # for row in raw_designer:
        #     for item in emp_data:
        #         if int(row['Designers'].strip()) == item['emp_code']:
        #             row['Designer_Name'] = item['name']     
            
        #     designer_name = row['Designer_Name']
        #     buyer_code = row['Buyer_Code']
            
        #     if buyer_code in buyer_code_str:
        #         if designer_name not in designer_report:
        #             designer_report[designer_name] = []  # Initialize an empty list
        #         designer_report[designer_name].append(row)  # Append the row to the list
        
        
        
        for row in raw_designer:
            design_codes = str(row['Designers']).split(',')
            designer_names = ''

            for code in design_codes:
                code = code.strip()
                for emp in emp_data:
                    if int(code) == int(emp['pay_code']):
                        designer_names += emp['name'] + ', '

            designer_names = designer_names.rstrip(', ')  # Remove trailing comma + space
            row['Designer_Name'] = designer_names

            buyer_code = row['Buyer_Code']
            
            if buyer_code in buyer_code_str:
                if designer_names not in designer_report:
                    designer_report[designer_names] = []
                designer_report[designer_names].append(row)
        
        # designer_report = []
    
        # for row in raw_designer:
        #     for item in emp_data:                
        #         if int(row['Designers'].strip()) == item['emp_code']:
        #             row['Designer_Name'] = item['name'] 
            
        #     is_same = False
                        
        #     for val in designer_report:
        #         if row['Designer_Name'] == val['Designer_Name']:
        #             val['details'].append(row)
        #             is_same = True
        #             break

        #     if not is_same:
        #         designer_report.append({
        #             'Designer_Name': row['Designer_Name'],
        #             'details': [row]
        #         })

        # ---------------------------- [ Tertiary Report Data format ] -------------------------
        merchant_report = {}

        for row in raw_merchant:
            merchant_name = row['Merchant_Name']
            buyer_code = row['Buyer_Code']
            
            if buyer_code in buyer_code_str:
                if merchant_name not in merchant_report:
                    merchant_report[merchant_name] = []  # Initialize an empty list
                merchant_report[merchant_name].append(row)  # Append the row to the list
        
        context = {
            "main_buttons":True,
            "base_rights":request.base_rights,
            "table_report": True,
            "secondary_report": True,
            "tertiary_report": True,
            'from_date' : Start_Date,
            'to_date' : End_Date,
            'main_thead' : main_thead,
            'second_thead' : second_thead,
            'third_thead' : third_thead,
            'default_report' : default_report,
            'designer_report' : designer_report,
            'merchant_report' : merchant_report,
            'current_date': current_date
        }
        
        return render(request, 'report/designReport_New.html', context)
    
    def post(self, request):
        
        return redirect('NewDesignReportPage')