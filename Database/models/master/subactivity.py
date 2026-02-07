from django.db import models
from Database.models import *

class SubActivity(models.Model):
    id = models.AutoField(primary_key=True , db_column= "Id")
    sub_activity_id = models.IntegerField(db_column="Sub_Activity_Id",unique=True)
    sub_activity_name = models.CharField(max_length=100,db_column="Sub_Activity_Name")
    activity_id = models.ForeignKey(Activity,on_delete=models.CASCADE,db_column='Activity_Id',to_field="activity_id")
    status = models.CharField(max_length=50,db_column="Status")
    created_at = models.DateTimeField(auto_now_add=True,db_column="Created_At")
    created_by = models.ForeignKey(Employee, on_delete=models.CASCADE, db_column="Created_By", to_field="empcode")
    active = models.BooleanField(default=True,db_column="Active")
    
    class Meta:
        db_table = "Sub_Activity_Mt"
        unique_together = ('activity_id','sub_activity_name')