from django.db import models
from django.shortcuts import render,redirect
from Database.models import *

class Line(models.Model):
    id = models.AutoField(primary_key=True,db_column="Id")
    code_id = models.IntegerField(db_column="Code_Id")
    line_code = models.CharField(max_length=50,db_column="Line_Code",unique=True)
    line_name = models.CharField(max_length=150,db_column="Line_Name")
    floor_code = models.ForeignKey(Floor,on_delete=models.CASCADE,db_column="Floor_Id",to_field="floor_code")
    line_type = models.CharField(max_length=150,db_column="Line_Type")
    unit = models.ForeignKey(Unit , on_delete=models.CASCADE,db_column="Unit",to_field="unit_code")
    active = models.BooleanField(default=True,db_column="Active")
    
    class Meta:
        db_table = "Line"