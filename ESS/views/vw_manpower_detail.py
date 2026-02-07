from django.views import View
from django.shortcuts import render,redirect
from django.db import connection
from datetime import date, datetime, timedelta
from django.http import JsonResponse
from UserInterface.utils import Export_Excel
from django.http import HttpResponse

class ManPowerDtlView(View):
    def get(self, request):
        
        payroll_unit = request.GET.get('unit')
        payroll_department = request.GET.get('department')
        ReportView = request.GET.get('view') or 'BuyerWise'
        
        relax_minutes = request.GET.get('minutes') or 0
        # relaxation_time = (datetime.strptime('09:30', '%H:%M') + timedelta(minutes=int(relax_minutes))).strftime('%H:%M')
        
        from_date = request.GET.get('from_date') or date.today()
        to_date = request.GET.get('to_date') or date.today()
        
        current_date = date.today().strftime('%d-%b-%y')
        
        with connection.cursor() as cursor:
            
            # ============= [ Get the Department on Selecting the Unit ] ===========================
            if call:= request.GET.get('call'):
                if call == 'get_dept':
                    if unit := request.GET.get('unit'):
                        
                        cursor.execute(""" EXEC Proc_ESS_BindData @flag = %s, @UnitNAME = %s """, ['PayrollDepartment',unit])
                        dept = [{cursor.description[i][0]: value for i, value in enumerate(row)}for row in cursor.fetchall()]
                        
                        context = { 'dept': dept }
                        return JsonResponse(context, safe=False)
                else:
                    return JsonResponse([], safe=False)
            
            
            # -------------- [ unit dropdown ] -----------------------------
            cursor.execute(""" EXEC Proc_ESS_BindData @flag = %s """,['PayrollUnit'])
            unit_dropdown = [{cursor.description[i][0]: (value.strip() if isinstance(value, str) else value) for i, value in enumerate(row)} for row in cursor.fetchall()]\
                
            # ------------------------------- [ Detail Report ( 1st & 2nd Report ) ] --------------------------
            if (payroll_unit or payroll_department) and (ReportView == 'BuyerWise' or ReportView == 'MerchantWise'):
                
                cursor.execute(""" EXEC GetEmployeeDataOrCount @Flag = %s """, ['DETAIL'])
                detail_report = [{cursor.description[i][0]: (value.strip() if isinstance(value, str) else value) for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # ------------------------------- [ Late/Absent Report ] -----------------------------
            if ReportView == 'Shipped':
                
                cursor.execute(""" EXEC GetLateAbsent @startdate = %s , @enddate = %s, @LateMarkTime = %s """, [from_date, to_date, relax_minutes])
                late_absent_data = [{cursor.description[i][0]: (value.strip() if isinstance(value, str) else value) for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # ------------------------------- [ Count Report ] --------------------------
            elif ReportView == 'UnitWise' or  ReportView == 'AllDetails' or  ReportView == 'NotRequired':
                
                cursor.execute(""" EXEC DailyManpowerVsPayroll @Flag = %s """, ['PAYROLL_VS_TODAY'])
                Today_ManPower = [{ cursor.description[i][0].replace('-', '').replace('_', '').replace('/', ''): (value.strip() if isinstance(value, str) else value) for i, value in enumerate(row) } for row in cursor.fetchall() ]
            
            
            # ------------------------------ [ UnitName For Tertiary Report thead ] ----------------------
            sql = """ select distinct PAYROLL_UNIT_NAME from FINANCIALYEAR where ACTIVE = 1 """
            cursor.execute(sql)
            unit_data =  [{cursor.description[i][0]: value for i, value in enumerate(row)}for row in cursor.fetchall()]
            
            unit_name_list = [row['PAYROLL_UNIT_NAME'] for row in unit_data]
            
            cursor.close()
            
        # ----------------------[ For late/absent Report ] -------------------
        late_absent_final = {}
        emp_totals = {}

        if ReportView == 'Shipped':
            
            for row in late_absent_data:
                
                if row.get('Attendance_status') == 'On Time':
                    continue  # Skip "On Time" records
                
                emp_code = row.get('Emp_Code')
                in_tm = row.get('IN_TM', '')
                shift_time = row.get('Shift_time')

                if not in_tm:
                    if int(relax_minutes) > 0:
                        continue
                    else:
                        total_minutes = 0
                        row['late_In_Hrs'] = "0 hr 0 min"
                        row['Late_Minutes'] = 0
                else:
                    in_tm_obj = datetime.strptime(in_tm, '%H:%M')
                    shift_time_obj = datetime.strptime(shift_time, '%H:%M')

                    late_delta = in_tm_obj - shift_time_obj
                    total_minutes = max(0, int(late_delta.total_seconds() // 60))
                    hours = total_minutes // 60
                    minutes = total_minutes % 60
                    row['late_In_Hrs'] = f"{hours} hr {minutes} min"
                    row['Late_Minutes'] = total_minutes
                    

                emp_totals[emp_code] = emp_totals.get(emp_code, 0) + total_minutes

                attendance_status = row['Attendance_status']
                late_absent_final.setdefault(attendance_status, []).append(row)

            # Append total row per Emp_Code
            for attendance_status, rows in late_absent_final.items():
                result_with_totals = []
                current_emp = None
                current_name = None

                for row in rows:
                    emp_code = row.get('Emp_Code')

                    if current_emp is None:
                        current_emp = emp_code
                        current_name = row.get('NAME')

                    if emp_code != current_emp:
                        total_minutes = emp_totals.get(current_emp, 0)
                        total_hours = total_minutes // 60
                        total_mins = total_minutes % 60

                        total_row = {
                            'NAME': current_name + '( Grand Total )',
                            'Emp_Code': '',
                            'Late_Minutes': f"{total_hours} hr {total_mins} min",
                            'Attendance_status': attendance_status,
                            'is_total_row': True
                        }
                        result_with_totals.append(total_row)

                        # Update for new employee
                        current_emp = emp_code
                        current_name = row.get('NAME')

                    result_with_totals.append(row)

                # Add total for the last employee
                if current_emp is not None:
                    total_minutes = emp_totals.get(current_emp, 0)
                    total_hours = total_minutes // 60
                    total_mins = total_minutes % 60

                    total_row = {
                        'NAME': current_name,
                        'Emp_Code': '',
                        'Late_Minutes': f"{total_hours} hr {total_mins} min",
                        'Attendance_status': attendance_status,
                        'is_total_row': True
                    }
                    result_with_totals.append(total_row)

                # 👉 Add serial numbers only to data rows
                serial_no = 1
                for row in result_with_totals:
                    if row.get('Emp_Code'):  # actual data row
                        row['serial_no'] = serial_no
                        serial_no += 1
                    else:
                        row['serial_no'] = ''  # total rows

                # Update the final dict
                late_absent_final[attendance_status] = result_with_totals

  
  
        # ---------------------- [ For 3 Similar Reports of ManPower ] ------------------------
        final_ManPower = []
        present_summary = []
        
        if ReportView == 'UnitWise' or  ReportView == 'AllDetails' or  ReportView == 'NotRequired':
            
            # Step 1: Group by Department
            for row in Today_ManPower:
                
                # ------ [ Update or append to present_summary ] --------
                is_exists = False
                desg = row['Designation']
                
                total_present = (
                    (row.get('A113TodayPresent') or 0) +
                    (row.get('F2930TodayPresent') or 0) +
                    (row.get('F38TodayPresent') or 0) +
                    (row.get('G2829TodayPresent') or 0) +
                    (row.get('F37TodayPresent') or 0)
                )
                
                for val in present_summary:
                    if val['Desg_Grp'] == desg:
                        val['TotalPresent'] += total_present
                        is_exists = True
                        break

                if not is_exists:
                    present_summary.append({
                        'Desg_Grp': desg,
                        'TotalPresent': total_present
                    })
                
                
                # ------- [ Update or append to final_ManPower by Department ]  -----------
                is_same = False
                for item in final_ManPower:
                    if row['Department'] == item['Department']:
                        item['Details'].append(row)
                        is_same = True
                        break
                    
                if not is_same:
                    final_ManPower.append({
                        'Department': row['Department'],
                        'Details': [row]
                    })

                    
        # Step 2: Calculate total 'TodayPresent' for each row
        for dept in final_ManPower:
            for row in dept['Details']:
                total_present = 0
                for key, value in row.items():
                    if key.endswith('TodayPresent') and isinstance(value, (int, float)):
                        total_present += value
                row['TodayPresentTotal'] = total_present


        # Step 3: Add "TOTAL" row for each Department
        for dept in final_ManPower:
            total_row = {
                'Department': dept['Department'],
                'Designation': 'TOTAL'
            }

            # Initialize totals for numeric fields
            keys = [key for key in dept['Details'][0].keys() if key not in ('Department', 'Designation')]
            for key in keys:
                total_row[key] = 0

            # Sum values
            for detail in dept['Details']:
                for key in keys:
                    value = detail.get(key)
                    if isinstance(value, (int, float)):
                        total_row[key] += value if value is not None else 0
                    elif value is None:
                        # Ensure all keys exist
                        if key not in total_row:
                            total_row[key] = 0

            # Append department total row
            dept['Details'].append(total_row)


        # Step 4: Calculate Grand Total across all departments
        grand_total_row = {
            'Department': 'GRAND TOTAL',
            'Designation': '---'
        }


        # Use keys from any department total row
        if final_ManPower:
            sample_total = final_ManPower[0]['Details'][-1]  # Last row is the TOTAL row
            keys = [key for key in sample_total.keys() if key not in ('Department', 'Designation')]

            for key in keys:
                grand_total_row[key] = 0

            for dept in final_ManPower:
                dept_total = dept['Details'][-1]  # The last item in Details is the total row
                for key in keys:
                    value = dept_total.get(key)
                    if isinstance(value, (int, float)):
                        grand_total_row[key] += value if value is not None else 0
                    elif value is None:
                        if key not in grand_total_row:
                            grand_total_row[key] = 0


        # Step 5: Append grand total as a final "Department"
        final_ManPower.append({
            'Department': 'GRAND TOTAL',
            'Details': [grand_total_row]
        })
        
        

        # ------------------------ [ Detail Report ( 1st & 2nd Report ) ] ------------------------
        final_dtl_report = {}
        final_sum_report = []
        
        if payroll_unit and ( ReportView == 'BuyerWise' or ReportView == 'MerchantWise' ):
            for row in detail_report:
                if row['PAYROLL_UNIT_NAME'] != payroll_unit:
                    continue
                if payroll_department and row['DEPARTMENT'] != payroll_department:
                    continue

                category = row['CATEGORY']
                department = row['DEPARTMENT']

                emp_data = {
                    'Emp_Code': row['Emp_Code'],
                    'NAME': row['NAME'],
                    'DESIGNATION': row['DESIGNATION'],
                    'PAYROLL_UNIT_NAME': row['PAYROLL_UNIT_NAME'],
                    'present_status': row['IN_TM']
                }

                if category not in final_dtl_report:
                    final_dtl_report[category] = {}
                if department not in final_dtl_report[category]:
                    final_dtl_report[category][department] = []

                final_dtl_report[category][department].append(emp_data)

            for row in detail_report:
                if row['PAYROLL_UNIT_NAME'] != payroll_unit:
                    continue
                if payroll_department and row['DEPARTMENT'] != payroll_department:
                    continue

                category = row['CATEGORY']
                department = row['DEPARTMENT']
                designation = row['DESIGNATION']
                empcode = row['Emp_Code']
                name = row['NAME']
                unit_name = row['PAYROLL_UNIT_NAME']
                present_status = row['IN_TM']

                category_found = False

                for cat_block in final_sum_report:
                    if category in cat_block:
                        category_found = True
                        department_found = False

                        for dept_block in cat_block[category]:
                            if dept_block['DEPARTMENT'] == department:
                                dept_block['Total_Count'] += 1
                                dept_block['present_status'] += 1 if present_status else 0
                                department_found = True

                                designation_found = False
                                for desg in dept_block['Member_Dtls']:
                                    if desg['DESIGNATION'] == designation:
                                        desg['Count'] += 1
                                        desg['members'].append({
                                            'Emp_Code': empcode,
                                            'NAME': name,
                                            'PAYROLL_UNIT_NAME': unit_name,
                                            'present_status': present_status
                                        })
                                        designation_found = True
                                        break

                                if not designation_found:
                                    dept_block['Member_Dtls'].append({
                                        'DESIGNATION': designation,
                                        'Count': 1,
                                        'members': [{
                                            'Emp_Code': empcode,
                                            'NAME': name,
                                            'PAYROLL_UNIT_NAME': unit_name,
                                            'present_status': present_status
                                        }]
                                    })
                                break  # done with department

                        if not department_found:
                            cat_block[category].append({
                                'DEPARTMENT': department,
                                'Total_Count': 1,
                                'present_status': 1 if present_status else 0,
                                'Member_Dtls': [{
                                    'DESIGNATION': designation,
                                    'Count': 1,
                                    'members': [{
                                        'Emp_Code': empcode,
                                        'NAME': name,
                                        'PAYROLL_UNIT_NAME': unit_name,
                                        'present_status': present_status
                                    }]
                                }]
                            })

                        break  # done with category

                if not category_found:
                    final_sum_report.append({
                        category: [{
                            'DEPARTMENT': department,
                            'Total_Count': 1,
                            'present_status': 1 if present_status else 0,
                            'Member_Dtls': [{
                                'DESIGNATION': designation,
                                'Count': 1,
                                'members': [{
                                    'Emp_Code': empcode,
                                    'NAME': name,
                                    'PAYROLL_UNIT_NAME': unit_name,
                                    'present_status': present_status
                                }]
                            }]
                        }]
                    })

        summary_total = {
            'Desg_Grp': 'Grand Total',
            'TotalPresent': 0
        }

        for row in present_summary:
            summary_total['TotalPresent'] += row.get('TotalPresent', 0)

        # Append the total row at the end
        present_summary.append(summary_total)
        
        # Flatten all details into a list
        all_details = []
        for row in final_ManPower:
            all_details.extend(row['Details'])

        # Assign present_summary values to details one by one
        for i, val in enumerate(present_summary):
            if i < len(all_details):
                all_details[i]['Desg_Grp'] = val.get('Desg_Grp', '')
                all_details[i]['TotalPresent'] = val.get('TotalPresent', 0)
            else:
                break

        if excel:= request.GET.get('excel'):
            if excel == 'secondary_excel':
                final_data = []
                section_header = ['S No', 'Date', 'EmpCode', 'Name', 'Department', 'Designation', 'Unit', 'Shift Time', 'Punch On', 'Late Minutes', 'Status']

                for title, dtls in late_absent_final.items():
                    final_data.append([title])  # Section title row (to be merged in excel)
                    final_data.append(section_header)  # Add the header row for that section

                    rows = [
                        [row.get('dayno'), row.get('Emp_Code'), row.get('NAME'), row.get('DEPARTMENT'), row.get('DESIGNATION'),
                        row.get('PAYROLL_UNIT_NAME'), row.get('Shift_time'), row.get('IN_TM'), row.get('Late_Minutes'),
                        row.get('Attendance_status')] for row in dtls
                    ]

                    # Optionally add a serial number column if you want (1, 2, 3...)
                    rows = [[idx + 1] + r for idx, r in enumerate(rows)]

                    final_data.extend(rows)

                excel_buffer = Export_Excel(final_data, header=section_header, merge_cells={0: [(1, 1), (len(final_data) - len(rows) - 2, len(final_data) - len(rows) - 2)]})
                excel_buffer.seek(0)

                response = HttpResponse(
                    excel_buffer.getvalue(),
                    content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
                response['Content-Disposition'] = 'attachment; filename="inquiry_report.xlsx"'
                return response

        range3 = range(len(unit_name_list))
        
        context = {
            'base_rights': request.base_rights,
            "main_buttons":True,
            'first_report': True,
            'second_report': True,
            'third_report': True,
            'fourth_report': True,
            'fifth_report': True,
            'sixth_report': True,
            'unit_dropdown' : unit_dropdown,
            'final_sum_report' : final_sum_report,
            'final_dtl_report' : final_dtl_report, 
            'final_ManPower' : final_ManPower,
            'unit_name_list' : unit_name_list,
            'range3': range3, 
            'current_date': current_date,
            'late_absent_final': late_absent_final,
            'ReportView': ReportView,
            'from_date': from_date,
            'to_date': to_date,
        }
        
        return render(request, 'manpower_detail.html', context)
    
    def post(self, request):
        return redirect('ManPowerDtlPage')