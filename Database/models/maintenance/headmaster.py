from django.db import models
from Database.models import Unit

class HeadMt(models.Model):
    id = models.AutoField(db_column="Id" , primary_key=True)
    code_id = models.IntegerField(db_column="Code_Id")
    head_id = models.CharField(max_length=100, db_column="Head_Id", unique=True)
    head_name = models.CharField(max_length=150, db_column="Head_Name")
    frequency = models.CharField(max_length=100 , db_column="Frequency")
    type = models.CharField(max_length=100,db_column="Type")
    active = models.BooleanField(default=True,db_column="Active")

    class Meta:
        db_table = "Head_Mt"