from django.db import models
from Database.models import Employee

class Activity(models.Model):
    id = models.AutoField(primary_key=True , db_column= "Id")
    activity_id = models.IntegerField(db_column="Activity_Id",unique=True)
    activity_name = models.CharField(max_length=100,db_column="Activity_Name")
    Sample_Type = models.CharField(max_length=100,db_column="Sample_Type")
    type = models.CharField(max_length=100,db_column="Type")
    created_at = models.DateTimeField(auto_now_add=True,db_column="Created_At")
    created_by = models.ForeignKey(Employee, on_delete=models.CASCADE, db_column="Created_By", to_field="empcode")
    active = models.BooleanField(default=True,db_column="Active")
    
    class Meta:
        db_table = "Activity_Mt"