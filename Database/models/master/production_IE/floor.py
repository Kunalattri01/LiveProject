from django.db import models
from Database.models import *

class Floor(models.Model):
    id = models.AutoField(primary_key=True,db_column="Id")
    code_id = models.IntegerField(db_column="Code_Id")
    floor_code = models.CharField(max_length=50,db_column="Floor_Code",unique=True)
    floor_name = models.CharField(max_length=150,db_column="Floor_Name")
    unit = models.ForeignKey(Unit , on_delete=models.CASCADE,db_column="Unit",to_field="unit_code")
    active = models.BooleanField(default=True,db_column="Active")
    
    class Meta:
        db_table = "Floor"