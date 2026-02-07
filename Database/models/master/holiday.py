from django.db import models
from Database.models import Employee

class Holiday(models.Model):
    id = models.AutoField(primary_key=True,db_column='Id')
    code_id = models.IntegerField(db_column='Code_Id')
    holiday_code = models.CharField(max_length=50,db_column='Holiday_Code')
    hoilday_title = models.CharField(max_length=70,db_column='Holiday_Title')
    hoilday_date = models.DateField(db_column="Holiday_Date")
    holiday_unit = models.TextField(db_column="Holiday_Unit")
    hoilday_type = models.CharField(max_length=50,db_column="Holiday_Type")
    entry_on = models.DateTimeField(auto_now_add=True,db_column="Entry_On")
    entry_by = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column='Entry_by',to_field='empcode')
    active = models.BooleanField(default=True,db_column='Active')
    
    class Meta:
        db_table = 'Holiday_Mt'