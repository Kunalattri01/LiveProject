from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from datetime import datetime, date, timedelta
from calendar import Calendar, month_name
from django.utils.dateparse import parse_datetime
from django.contrib import messages
# from django.utils.dateparse import parse_datetime
# import json
from django.http import JsonResponse

class MeetingCalendarView(View):
    
    def get(self,request):
        
        entry_on = datetime.now()
        entry_by = request.session.get('userid')
        
        today = date.today()
        day_name = today.strftime('%A') 

        current_month = today.month
        current_year = today.year
        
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
            
        month_name_str = month_name[month]
        
        # Generate calendar for current month
        cal = Calendar(firstweekday=0)  # Monday start
        month_days = cal.itermonthdates(year, month)

        calendar_data = []
        for dates in month_days:
            calendar_data.append({
                'date': dates,
                'day_name': dates.strftime('%A'),
                'is_current_month': dates.month == month,  
                'event' : []
            })       
            
        # print('calendar_data',calendar_data)
        with connection.cursor() as cursor:
            
            sql = """ select EmpCode, EmpName from EmployeeDetails where Active = 1 order by EmpName """
            cursor.execute(sql)
            dropdown_emp = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
    
            cursor.execute(""" 
                Exec Proc_BindData
                @flag = %s 
                """,['BindHoliday'])
            
            off_days = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]

            # fetch = """	SELECT id, title, CAST(start_on AS Date) as Meeting_Date, start_on AS start, End_On, Visitor, ishman_team , Description, 
            #                 location, Entire_Day, Is_Cancel, Cancel_Remark, Links, Entry_by,
            #                 COUNT(*) OVER (PARTITION BY CAST(start_on AS DATE)) AS meetings_on_same_day
            #                 FROM Meeting_Schedule_Mt """
            
            fetch = """ SELECT id, title, CAST(start_on AS Date) as Meeting_Date, start_on AS start, End_On, Visitor, ishman_team , Description, 
                            location, Entire_Day, Is_Cancel, Cancel_Remark, Links, Entry_by,
                            COUNT(*) OVER (PARTITION BY CAST(start_on AS DATE)) AS meetings_on_same_day
                            FROM Meeting_Schedule_Mt where FORMAT(start_on, 'yyyy') = %s and FORMAT(start_on, 'MM') = %s
                            ORDER BY 
                            CASE 
                                WHEN CAST(start_on AS DATE) >= CAST(GETDATE() AS DATE) THEN 0 
                                ELSE 1 
                            END,
                            CAST(start_on AS DATE),
                            CASE 
                                WHEN Is_Cancel = 1 THEN 1 
                                ELSE 0 
                            END,
                            start_on """
            
            cursor.execute(fetch,(year, month))
            saved_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

            # print('saved_data',saved_data)
            
            if call:= request.GET.get('call'):
                if call == 'get_data':
                    Id = request.GET.get('id')
                    
                    fetch = """ select * from Meeting_Schedule_Mt where Id = %s and Entry_by = %s and Is_Cancel = 0 """
                    cursor.execute(fetch,(Id, entry_by))
                    particular_saved = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                    context = { 'saved_data': particular_saved }
                    return JsonResponse(context,safe=False)
                
                elif call == 'cancel_meeting':
                    
                    meetingId = request.GET.get('meetingId')
                    Cancel_Remark = request.GET.get('remark')
                    
                    if meetingId:
                        update = """ update Meeting_Schedule_Mt set Is_Cancel = 1 , Cancel_Remark = %s , Cancel_On = %s, Cancel_By = %s 
                                        where id = %s and Entry_by = %s  """
                        cursor.execute(update,(Cancel_Remark, entry_on, entry_by, meetingId, entry_by))
                        
                        message = { 'Status': 1, 'Message': 'Schedule Has Been Cancelled Successfully' }
                        
                        return JsonResponse(message,safe=False)
                    
                    else: 
                        
                        message = { 'Status': 0, 'Message': 'Unable to Cancel the Schedule' }
                        
                        return JsonResponse(message,safe=False)
                    
            cursor.close()
            
        new_calendar_data = []
        
        for row in calendar_data:
            is_exists = False
            for item in off_days:   
                if row['date']  == item['Holiday_Date']:
                    is_exists = True
                    new_calendar_data.append({
                        'date': row['date'],
                        'day_name':  row['day_name'],
                        'is_current_month': row['is_current_month'],
                        'is_holiday': True,
                        'holiday_title': item['Holiday_Title'],
                        'event' : []
                    })
                    
            if not is_exists:
                new_calendar_data.append({
                    'date': row['date'],
                    'day_name':  row['day_name'],
                    'is_current_month': row['is_current_month'],
                    'is_holiday': None,
                    'holiday_title': '',
                    'event' : []
                })
                    
                    
        final_data = []

        for row in new_calendar_data:
            # Gather all meetings that match this date
            meetings = [
                {
                    'id': item['id'],
                    'Title': item['title'],
                    'start': item['start'],
                    'End_On': item['End_On'],
                    'Visitor': item['Visitor'],
                    'ishman_team': item['ishman_team'],
                    'Description': item['Description'],
                    'location': item['location'],
                    'Entire_Day': item['Entire_Day'],
                    'Links': item['Links'],
                    'Meeting_Count': item['meetings_on_same_day'],
                    'Is_Cancel': item['Is_Cancel'],
                    'Entry_by': item['Entry_by'],
                }
                for item in saved_data if row['date'] == item['Meeting_Date']
            ]

            # If no meetings found, add a blank placeholder
            if not meetings:
                meetings = [{
                    'id': None,
                    'Title': None,
                    'start': None,
                    'End_On': None,
                    'Visitor': None,
                    'ishman_team': None,
                    'Description': None,
                    'location': None,
                    'Entire_Day': None,
                    'Links': None,
                    'Meeting_Count': None,
                }]

            # Append the final row
            final_data.append({
                'date': row['date'],
                'day_name': row['day_name'],
                'event_dtls': meetings,
                'event_dtls': meetings,
                'is_holiday': row['is_holiday'],
                'holiday_title': row['holiday_title'],
                'is_current_month': row['is_current_month'],
            })

        # meetings list 
        meetings_list = []
        for row in saved_data:
            same_day = False
            for item in meetings_list:
                if row['Meeting_Date'] == item['Meeting_Date'] :
                    same_day = True
                    item['meeting_dtls'].append(row)
                    
                    
            if not same_day:
                meetings_list.append({
                    'Meeting_Date': row['Meeting_Date'],
                    'Meeting_Day': row['Meeting_Date'].strftime('%A'),
                    'meeting_dtls': [row]
                })
        # print('meetings_list',meetings_list)
        
        # Day Calendar 
        time_slots = []
        for row in saved_data:
            time_slots.append({
                'title': row['title'],
                'description': row['Description'],
                'start_time': row['start'].strftime('%H:00'),
                'end_time': row['End_On'].strftime('%H:00'),
                'Visitor': row['Visitor'],
                'ishman_team': row['ishman_team'],
            }) 
        # print('time_slots------',time_slots)
        
        
        # for day calendar 
        hours = list(range(24))
        
        selected_date = request.GET.get('date', datetime.today().strftime('%Y-%m-%d'))
        
        context = {
            'calendar_data': final_data,
            'current_date': date.today(),
            'current_month': current_month,
            'current_year': current_year,
            'month_name': month_name_str,
            'year': year,
            'prev_month': prev_month,
            'prev_year': prev_year,
            'next_month': next_month,
            'next_year': next_year,
            'dropdown_emp': dropdown_emp,
            'time_slots': time_slots,
            'meetings': meetings,
            'selected_date': selected_date,
            'hours': hours,
            'meetings_list': meetings_list,
            # 'week_start': week_start,
            # 'week_end': week_end,
            # 'prev_week': week_start - timedelta(days=7),
            # 'next_week': week_start + timedelta(days=7),
        }
                
        return render(request, 'meeting_calendar.html', context)
    
    def post(self,request):
        
        meeting_id = request.POST.get('meeting_id')
        meetingTitle = request.POST.get('meetingTitle')
        location = request.POST.get('location')
        meetingLink = request.POST.get('meetingLink')
        startTime = parse_datetime(request.POST.get('startTime'))
        endTime = parse_datetime(request.POST.get('endTime'))
        allDay = 1 if request.POST.get('allDay') == 'on' else 0
        repeat = request.POST.get('repeat')
        description = request.POST.get('description')
        meetingWith = request.POST.get('meetingWith')
        # our_participants = request.POST.get('our_participants')
        our_participants = request.POST.getlist('our_participants')
        
        our_participants = ','.join(our_participants)
        entry_on = datetime.now()
        entry_by = request.session.get('userid')
        
        with connection.cursor() as cursor:
            
            if not meeting_id:
            
                insert = """ insert into Meeting_Schedule_Mt(Title, Visitor, Ishman_Team, Location, Links, Start_On, End_On, Entire_Day, 
                                    Description, Entry_On, Entry_by)
                                    values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """
                                
                cursor.execute(insert,(meetingTitle, meetingWith, our_participants, location, meetingLink, startTime, endTime, allDay, description, 
                                        entry_on, entry_by))
                
                messages.success(request, 'Meeting Scheduled Successfully')

            else:
                update = """ update Meeting_Schedule_Mt set Title = %s, Visitor = %s, Ishman_Team = %s, Location = %s, Links = %s, Start_On = %s, End_On = %s,
                                    Entire_Day = %s, Description = %s where id = %s """
                                    
                cursor.execute(update,(meetingTitle, meetingWith, our_participants, location, meetingLink, startTime, endTime, allDay, description, meeting_id))
                messages.warning(request, 'Meeting Updated Successfully')
                
            cursor.close()
            
        return redirect('MeetingCalendarPage')