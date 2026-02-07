from django.shortcuts import render, redirect
from django.views import View
from django.db import connection, transaction
from django.contrib import messages
from datetime import datetime

class PayrollESSView(View):
    def get(self, request):
        
        prev_year  = request.GET.get('prev_year')
        
        # Get current year
        now = datetime.now()
        current_year = now.year % 100  # Get last 2 digits, e.g., 2025 -> 25

        # Generate 3 future fiscal years (or 4 if needed)
        dropdown_yrs = [f"{y:02d}-{(y+1)%100:02d}" for y in range(current_year + 1, current_year + 4)]
        
        with connection.cursor() as cursor:
            
            # ---------------------- [ Prev Financial Yrs ] --------------------------------------
            sql_prev = """ SELECT DISTINCT FYEAR FROM FINANCIALYEAR ORDER BY FYEAR DESC """
            cursor.execute(sql_prev)
            dropdown_prev = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
            # ---------------------- [ table_data ] --------------------------------------
            sql_report = """ Select * from FINANCIALYEAR where FYEAR = %s order by ID """
            cursor.execute(sql_report, (prev_year, ))
            report_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
        
        search_indices = list(range(9))
        
        context = {
            "base_rights" : request.base_rights,
            "show_input_block": True,
            "dropdown_prev": dropdown_prev,
            "dropdown_yrs": dropdown_yrs,
            'report_data' : report_data,
            'search_indices' : search_indices,
        }
        
        return render(request, 'payroll_ess.html', context)
    
    
    def post(self, request):
        
        prev_year  = request.POST.get('prev_year') # to fetch the data for the financial year
        financial_year  = request.POST.get('current_year') # to insert the financial year data
        
        payroll_yr = financial_year.split('-')[0]
        
        is_saved = False
        
        try:
            with transaction.atomic():
                
                with connection.cursor() as cursor:
                    
                    # ---------------------- [ table_data ] --------------------------------------
                    sql_report = """ Select * from FINANCIALYEAR where FYEAR = %s and Report_Active_Unit = 1 order by ID """
                    cursor.execute(sql_report, (prev_year, ))
                    report_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                    if report_data:
                        
                        sql_update = """ update FINANCIALYEAR set ACTIVE = %s , Report_Active_Unit = %s where FYEAR = %s """
                        cursor.execute(sql_update, (0, 0, prev_year))
                        
                        for row in report_data:
                            
                            sql_insert = """ Insert into FINANCIALYEAR (FYEAR, PAYROLL_DB, PAYROLL_YEAR, PAYROLL_UNIT_CODE, PAYROLL_UNIT_NAME, ACTIVE, PAYROLL_NAME, Report_Active_Unit)
                                                Values (%s, %s, %s, %s, %s, %s, %s, %s) """
                                                
                            cursor.execute(sql_insert, (financial_year, row['PAYROLL_DB'], payroll_yr, row['PAYROLL_UNIT_CODE'], row['PAYROLL_UNIT_NAME'], row['ACTIVE'], row['PAYROLL_NAME'], row['Report_Active_Unit']))
                            
                            is_saved = True
                        
        except Exception as e:
            messages.warning(request, "OOPS! Failed to Save the data")
            return redirect('PayrollESSPage')
        
        if is_saved:
            messages.success(request, "Data has been saved successfully")
        
        return redirect('PayrollESSPage')