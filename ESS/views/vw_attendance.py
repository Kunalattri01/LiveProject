from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from datetime import datetime, timedelta, date
from django.http import JsonResponse
import json
import calendar
from Database.models import *

class AttendanceView(View):
    def get(self,request):
        
        status_mapping = {
            "P": "Present",
            "A": "Absent",
            "WO": "Weekly Off",
            "HD": "Holiday",
            "MS": 'MissPunch',
            'cl2': 'Half CL',
            'CL': 'CL',
            'H1': '2nd Half',
            'H2': '1st Half',
            'EL': 'EL',
        }
        
        attendance_data = ''
        in_out_data = ''
        # ============================= [ Attendance Calender ] ====================
        
        # from_date = request.GET.get('start_date') or datetime.now().replace(day=1).date()
        # to_date = request.GET.get('end_date') or datetime.now().date()
        
        month_str = request.GET.get('month') or datetime.now().strftime('%Y-%m')
        
        first_day = datetime.strptime(month_str, '%Y-%m').date() 
        # Get last day of the month
        last_day = date(first_day.year, first_day.month, calendar.monthrange(first_day.year, first_day.month)[1]) 
        
        empcode = request.session.get('userid')
        
        p_empcode = Employee.objects.filter(empcode = empcode).values('p_empcode')[0]
        p_empcode = p_empcode['p_empcode']
        
        
        
        with connection.cursor() as cursor:
            if p_empcode:           
                cursor.execute(""" EXEC ProcGetAttendance
                                    @startDate = %s,
                                    @EndDate = %s,
                                    @EMPCODE = %s
                            """,[first_day, last_day, p_empcode])
                
                records = [{cursor.description[i][0]: (value.strip() if isinstance(value, str) else value) for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.execute(""" EXEC Proc_ESS_BindData
                            @flag = %s """,['PayrollUnit'])

            unit_dropdown = [{cursor.description[i][0]: (value.strip() if isinstance(value, str) else value) for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
            cursor.close()
            
        # Transform Data
        if p_empcode:
            
            attendance_data = {
                record["dayno"].day: status_mapping.get(record["status"], "Unknown")
                for record in records
            }
            
            in_out_data = {
                record["dayno"].day: {
                    "in_tm": record["in_tm"],
                    "out_tm": record["out_tm"]
                }
                for record in records
            }
        
        # =============================== [ Intermediate Report ] ================================
        if call:= request.GET.get('call'):
            if call == 'get_report':
                Year = request.GET.get('Year')
                Month = request.GET.get('Month')
                
                if Year and Month:
                    Year, Month = int(Year), int(Month)

                    from_date = datetime(Year, Month, 1).strftime('%Y-%m-%d')

                    # Last day of the month (handles different days in months automatically)
                    last_day = calendar.monthrange(Year, Month)[1]  # Get the number of days in the month
                    to_date = datetime(Year, Month, last_day).strftime('%Y-%m-%d')
                    
                    with connection.cursor() as cursor:
                        
                        cursor.execute(""" EXEC ProcGetAttendance
                                @startDate = %s,
                                @EndDate = %s,
                                @EMPCODE = %s
                        """,[from_date, to_date, p_empcode])
                        
                        report_data = [{cursor.description[i][0]: (value.strip() if isinstance(value, str) else value) for i, value in enumerate(row)} for row in cursor.fetchall()]
                        cursor.close()
                        
                    return JsonResponse(report_data,safe=False)
                else:
                    return JsonResponse([],safe=False)
                
            elif call == 'fetch_dtl':
                
                dtl_year = request.GET.get('dtl_year')
                dtl_month = request.GET.get('dtl_month')
                
                quoter = request.GET.get('quoter')
                
                dtl_unit = request.GET.get('dtl_unit')
                dtl_dept = request.GET.get('dtl_dept') or None
                dtl_emp = request.GET.get('dtl_emp') or None
                
                print('dtl_emp',dtl_emp)
                
                if dtl_year and dtl_month:
                    Year, Month = int(dtl_year), int(dtl_month)

                    from_date = datetime(Year, Month, 1).strftime('%Y-%m-%d')

                    # Last day of the month (handles different days in months automatically)
                    last_day = calendar.monthrange(Year, Month)[1]  # Get the number of days in the month
                    to_date = datetime(Year, Month, last_day).strftime('%Y-%m-%d')
                    
                    # print('from_date', from_date)
                    # print('to_date', to_date)
                    # print('dtl_dept', dtl_dept)
                    # print('dtl_unit', dtl_unit)
                    # print('dtl_emp', dtl_emp)
                    
                elif dtl_year and quoter:
                    Year , Quarter = int(dtl_year), int(quoter)
                    
                    quarter_ranges = {
                        1: (1, 3),
                        2: (4, 6),
                        3: (7, 9),
                        4: (10, 12)
                    }
                    
                    if Quarter in quarter_ranges:
                        
                        start_month, end_month = quarter_ranges[Quarter]
                        from_date = datetime(Year, start_month, 1).strftime('%Y-%m-%d')

                        # Get the last day of the end month
                        last_day = calendar.monthrange(Year, end_month)[1]
                        to_date = datetime(Year, end_month, last_day).strftime('%Y-%m-%d')
                    
                with connection.cursor() as cursor:
                    cursor.execute(""" EXEC GetAttendanceSummary 
                                    @startdate = %s,
                                    @enddate = %s,
                                    @deptcode = %s,
                                    @UnitNAME = %s,
                                    @empcode = %s
                                """, [from_date, to_date, dtl_dept, dtl_unit, dtl_emp])
                    
                    report_data = [{cursor.description[i][0]: (value.strip() if isinstance(value, str) else value) for i, value in enumerate(row)} for row in cursor.fetchall()]
                    cursor.close()
                    
                    return JsonResponse(report_data,safe=False)
                
            elif call == 'get_dept':
                
                unit = request.GET.get('unit')
                if unit:
                    with connection.cursor() as cursor:
                        
                        cursor.execute(""" EXEC Proc_ESS_BindData
                                    @flag = %s, @UnitNAME = %s """, ['PayrollDepartment',unit])
                        
                        dept = [{cursor.description[i][0]: value for i, value in enumerate(row)}for row in cursor.fetchall()]
                        
                        cursor.execute(""" EXEC Proc_ESS_Binddata 
                                    @flag = %s, @UnitNAME = %s """, ['PayrollEmployeeBind',unit])
                        
                        employee = [{cursor.description[i][0]: value for i, value in enumerate(row)}for row in cursor.fetchall()]
                        
                        cursor.close()
                        
                        context = {
                            'dept': dept,
                            'employee': employee,
                        }
                    
                    return JsonResponse(context,safe=False)
                
                else:
                    return JsonResponse([],safe=False)
                
        months = [
                {"value": f"{i:02d}", "name": datetime(2022, i, 1).strftime("%B")}
                for i in range(1, 13)
            ]
                
        context = {
            "base_rights" : request.base_rights,
            'attendance_data': json.dumps(attendance_data),
            'in_out_data': json.dumps(in_out_data),
            "months":months,
            'unit_dropdown': unit_dropdown,
        }
        return render(request,'attendance.html',context)
    
    
    def post(self,request):
        return redirect(request,'AttendancePage')