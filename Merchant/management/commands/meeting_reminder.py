from django.core.management.base import BaseCommand
from django.db import connection
from datetime import date, datetime
from collections import defaultdict
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings

class Command(BaseCommand):
    help = 'Send meeting reminder emails'

    def handle(self, *args, **kwargs):
        
        current_date = date.today()
        personalized_mail = defaultdict(lambda: defaultdict(list))

        with connection.cursor() as cursor:
            sql = """ 
               select M.Id, M.Title, M.Visitor, M.Ishman_Team, E.Emp_Email, M.Location, M.Links, M.Description, M.Start_On, M.End_On 
                    from Meeting_Schedule_Mt M
                    CROSS APPLY 
                        STRING_SPLIT(M.Ishman_Team, ',') AS split_team
                    LEFT JOIN 
                        EmployeeDetails E ON LTRIM(RTRIM(split_team.value)) = E.EmpName AND E.Active = 1
                    --left join EmployeeDetails E on M.Ishman_Team = E.EmpName and E.Active = 1
                    where M.Is_Cancel = 0 and M.Rcv_Mail = 1 --- and M.Id in (21, 24)
                    and CAST(M.Start_On as date) = %s
            """
            cursor.execute(sql,(current_date,))
            meeting_data = [ {cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

        for row in meeting_data:
            personalized_mail[row['Emp_Email']][row['Title']].append({
                'Visitor': row['Visitor'],
                'Ishman_Team': row['Ishman_Team'],
                'Location': row['Location'],
                'Links': row['Links'],
                'Description': row['Description'],
                'Start_On': row['Start_On'],
                'End_On': row['End_On'],
            })

        for email, meeting_data in personalized_mail.items():
            recipient = email  # Change to `email` to send to actual employee
            subject = "Meeting Reminder: Details of Scheduled Meetings for Today"

            html_message = render_to_string(
                'base/mail_templates/meeting_reminder.html',
                {'meeting_data': dict(meeting_data), 'recipient': email}
            )

            send_mail(
                subject,
                "",
                settings.EMAIL_HOST_USER,
                [recipient],
                html_message=html_message,
                fail_silently=True,
            )

            self.stdout.write(self.style.SUCCESS(f'Mail sent successfully to {recipient}'))
