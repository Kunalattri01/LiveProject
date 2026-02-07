from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from datetime import datetime , date
from django.contrib import messages
from django.utils.dateparse import parse_datetime
import json
from django.http import JsonResponse


class DateTimeEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (datetime, date)):
            return obj.isoformat()  # e.g., "2025-04-08T18:24:00"
        return super().default(obj)

class MeetingCalendarView(View):
    def get(self,request):
        
        entry_on = datetime.now()
        entry_by = request.session.get('userid')
        
        with connection.cursor() as cursor:
            
            sql = """ select EmpCode, EmpName from EmployeeDetails where Active = 1 order by EmpName """
            cursor.execute(sql)
            dropdown_emp = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            if call:= request.GET.get('call'):
                if call == 'get_data':
                    meetingId = request.GET.get('meetingId')
                    Cancel_Remark = request.GET.get('remark')
                    
                    if meetingId:
                        update = """ update Meeting_Schedule_Mt set Is_Cancel = 1 , Cancel_Remark = %s , Cancel_On = %s, Cancel_By = %s 
                                        where id = %s  """
                        cursor.execute(update,(Cancel_Remark, entry_on, entry_by, meetingId))
                        
                        message = {
                            'Status': 1,
                            'Message': 'Schedule Has Been Cancelled Successfully'
                        }
                        
                        return JsonResponse(message,safe=False)
                    
                    else: 
                        message = {
                            'Status': 0,
                            'Message': 'Unable to Cancel the Schedule'
                        }
                        
                        return JsonResponse(message,safe=False)

            # fetch = """ SELECT title, start_on AS start, End_On FROM Meeting_Schedule_Mt  """
            fetch = """	SELECT id, title, start_on AS start, End_On, Visitor, ishman_team , Description, location, Entire_Day, Is_Cancel, 
                            Cancel_Remark, Links,
                            COUNT(*) OVER (PARTITION BY CAST(start_on AS DATE)) AS meetings_on_same_day
                            FROM Meeting_Schedule_Mt """
            cursor.execute(fetch)
            saved_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # cursor.close()
            
            result = []
            for row in saved_data:
                result.append({
                    'id': row['id'],
                    'title': row['title'],
                    'start': row['start'],
                    'end': row['End_On'],
                    'description': row['Description'],
                    'url': row['Links'],
                    'location': row['location'],
                    'visitors': row['Visitor'],
                    'ishman_team': row['ishman_team'],
                    'classNames': 'cancelled-event' if row['Is_Cancel'] == 1 else None,
                    'allDay': row['Entire_Day'],
                    'extendedProps': {
                        'meetings_on_same_day': row['meetings_on_same_day']
                    }
                })
            
        
            cursor.execute(""" 
                    Exec Proc_BindData
                    @flag = %s 
                    """,['BindHoliday'])
            
            off_days = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            off_days_list = [row['Holiday_Date'] for row in off_days]
            
            context = {
                'saved_data': json.dumps(result, cls=DateTimeEncoder),
                'off_days': json.dumps(off_days_list, cls=DateTimeEncoder),
                'dropdown_emp': dropdown_emp,
            }
        
        return render(request,'meeting_calendar.html',context)
    
    
    def post(self,request):
        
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
            
            insert = """ insert into Meeting_Schedule_Mt(Title, Visitor, Ishman_Team, Location, Links, Start_On, End_On, Entire_Day, Repeat_On, 
                                Description, Entry_On, Entry_by)
                                values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """
                            
            cursor.execute(insert,(meetingTitle, meetingWith, our_participants, location, meetingLink, startTime, endTime, allDay, repeat, description, 
                                    entry_on, entry_by))
            cursor.close()
            
            messages.success(request, 'Mail sent successfully!')
        
        return redirect('MeetingCalendarPage')