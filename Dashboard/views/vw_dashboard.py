from django.views import View
from django.shortcuts import render, redirect
from django.db import connections, connection
from django.db.models import F , Q
from Database.models import * 
from datetime import date
import calendar

class DashboardView(View):
    
    def get(self, request):
        
        base_url = request.build_absolute_uri('/')  # will return http://127.0.0.1:8000/
        
        # ==================================[ calendar ] ======================
        today = date.today()
        
        # year = today.year
        # month = today.month
        
        month = int(request.GET.get('month', today.month))
        year = int(request.GET.get('year', today.year))
        
        if month == 1:
            prev_month = 12
            prev_year = year - 1
        else:
            prev_month = month - 1
            prev_year = year

        if month == 12:
            next_month = 1
            next_year = year + 1
        else:
            next_month = month + 1
            next_year = year
        
        # Generate calendar for current month
        cal = calendar.Calendar(firstweekday=0)  # Monday start
        month_days = cal.itermonthdates(year, month)

        calendar_data = []
        for dates in month_days:
            calendar_data.append({
                'date': dates,
                'day_name': dates.strftime('%A'),
                'is_current_month': dates.month == month and dates.year == year  # ← This line adds the flag
            })  
        
        with connection.cursor() as cursor:
            
            # fetch = """	SELECT id, title, CAST(start_on AS Date) as Meeting_Date, start_on AS start, End_On, Visitor, ishman_team , Description, location, Entire_Day, Is_Cancel, 
            #     Cancel_Remark, Links,
            #     COUNT(*) OVER (PARTITION BY CAST(start_on AS DATE)) AS meetings_on_same_day
            #     FROM Meeting_Schedule_Mt """
            
            # fetch = """ select Count(*) as Meeting_Count, CAST(start_on AS Date) as Meeting_Date from Meeting_Schedule_Mt group by 
            #                 CAST(start_on AS Date) """
            
            # fetch = """ select Count(*) as Meeting_Count, CAST(start_on AS Date) as Meeting_Date -- , Ishman_Team 
            #                 from Meeting_Schedule_Mt where Is_Cancel = 0 group by 
            #                     CAST(start_on AS Date) -- , Ishman_Team """
            
            fetch = """ SELECT COUNT(*) AS Meeting_Count, CAST(start_on AS DATE) AS Meeting_Date, STRING_AGG( Ishman_Team, ', ') AS Ishman_Team
                                FROM Meeting_Schedule_Mt
                                WHERE Is_Cancel = 0
                                GROUP BY CAST(start_on AS DATE)
                                ORDER BY Meeting_Date; """
                
            cursor.execute(fetch)
            schedule = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            cursor.close()

        final_data = []

        for row in calendar_data:
            is_meeting = False
            for item in schedule:
                if row['date'] == item['Meeting_Date']:
                    is_meeting = True
                    final_data.append({
                        'date': row['date'],
                        'day_name': row['day_name'],
                        'Meeting_Count': item['Meeting_Count'],
                        'is_current_month': row['is_current_month'],  # Add this
                        'Participants' : [p.strip() for p in item['Ishman_Team'].split(',')],
                        # 'Participants' : None,
                    })
                    
            if not is_meeting:
                
                final_data.append({
                    'date': row['date'],
                    'day_name': row['day_name'],
                    'Meeting_Count': None,
                    'is_current_month': row['is_current_month'],  # Add this
                    'Participants' : None,
                })
                            
        # ============================= [ PAYROLL CONNECTION ] ============================
        # with connections['PAYROLL'].cursor() as cursor:
        #     # sql_wishes = f""" select 
        #     #                 e.emp_code,e.name,e.dep_code,p.desc1 AS DEPT,e.des_code,d.desc1 AS DESIGNATION,e.g_code
        #     #                 ,CAST(e.dob AS DATE) dob
        #     #                 from payroll_01_24.dbo.employee e
        #     #                 join payroll_01_24.dbo.designation d on d.des_code=e.des_code
        #     #                 join payroll_01_24.dbo.department p on p.dep_code=e.dep_code
        #     #                 WHERE FORMAT(e.dob, 'dd-MM')=FORMAT(GETDATE(), 'dd-MM')
        #     #                 and  E.resign=0 and  e.des_code not in(21,58) 
        #     #                 order by p.desc1 """
            
        #     sql_wishes = """ select 
        #                     e.emp_code,e.name,e.dep_code,p.desc1 AS DEPT,e.des_code,d.desc1 AS DESIGNATION,e.g_code
        #                     ,CAST(e.dob AS DATE) dob
        #                     from employee e
        #                     join designation d on d.des_code=e.des_code
        #                     join department p on p.dep_code=e.dep_code
        #                     WHERE FORMAT(e.dob, 'dd-MM') = FORMAT(GETDATE(), 'dd-MM')
        #                     and  E.resign=0 and  e.des_code not in(21,58) AND E.cat_code in (4,5)
        #                     order by p.desc1 """
        #     cursor.execute(sql_wishes)
        #     # data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
        #     data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
        #     cursor.close() #don't forget to close cursor
            
        # =============================== [ Alerts Condition ] =================================
        
        current_Date = date.today() 
     
        # overdue_style = Design.objects.filter(Q(ready_date__gt=F('ready_target_date')) | Q(ready_date__gt = current_Date))
        overdue_style = Design.objects.filter(Q(ready_target_date__lt = current_Date) & Q(ready_date = None)) 

        login_desg = Employee.objects.filter(empcode = request.session.get('userid')).values_list('emp_desg__desg_name', flat=True)
        
        courier_late = Design.objects.filter(Q(target_submission_date__lt = current_Date) & Q(courier_date=None) & Q(ready_date__isnull = False))

        alert_message = ''
        overdue_details = [] 
        data = []
        # if overdue_style and any(desg in ['Merchant', 'Designer','Developer'] for desg in login_desg):
        #     alert_message = "Attention! Some designs have exceeded their target deadlines."
        #     for design in overdue_style:
        #         overdue_details.append({
        #             'style': design.style_no,
        #         })
        # if courier_late and any(desg in ['Merchant', 'Designer','Developer'] for desg in login_desg):
        #     alert_message = "Attention! Some designs haven't been sent to the courier."
        #     for design in courier_late:
        #         overdue_details.append({
        #             'style': design.style_no,
        #         })
                
        # =============================== [ Default Data ] =====================================
        userid = request.session.get('userid')
        password = request.session.get('password')

        if not userid or not password:
            return redirect('LoginPage')

        context = {
            "page_name": True,
            "main_buttons": True,
            "data":data,
            "calendar_data": final_data,
            # 'alert_message': alert_message,
            'overdue_details': overdue_details,
            'month_name': date(year, month, 1).strftime('%B'),
            'month': month,
            'year': year,
            'prev_month': prev_month,
            'prev_year': prev_year,
            'next_month': next_month,
            'next_year': next_year,
            'current_date': date.today(),
            'base_url': base_url,
        }
        return render(request, "dashboard.html", context)

    def post(self, request):
        return redirect("DashboardPage")
