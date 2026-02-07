from django.db import models
from Database.models import HeadMt , Unit

class SubHeadMt(models.Model):
    id = models.AutoField(db_column="Id",primary_key=True)
    code_id = models.IntegerField(db_column="Code_Id")
    head_id = models.ForeignKey(HeadMt , on_delete=models.CASCADE , db_column="Head_Id",to_field="head_id")
    sub_head_id = models.CharField(max_length=150 ,db_column="Sub_Head_Id",unique=True)
    sub_head_name = models.CharField(max_length=150, db_column="Sub_Head_Name")
    unit = models.ForeignKey(Unit,on_delete=models.CASCADE,db_column="Unit",null=True,blank=True,to_field="unit_code")
    active = models.BooleanField(default=True,db_column="Active")

    class Meta:
       db_table = "SubHead_Mt"