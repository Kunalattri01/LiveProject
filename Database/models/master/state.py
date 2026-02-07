from django.db import models
from Database.models import *

class State(models.Model):
    id = models.AutoField(primary_key=True,db_column="Id")
    code_id = models.IntegerField(db_column="Code_Id")
    auto_state_code = models.CharField(max_length=50 , db_column = "Auto_State_Code", unique=True)
    auto_country_code = models.ForeignKey(Country , on_delete = models.CASCADE, db_column = "Auto_Country_Code" , to_field = "auto_country_code")
    state_code = models.CharField(max_length=15,db_column="State_Code",unique=True)
    state_name = models.CharField(max_length=100,db_column='State_Name')
    apps_state_code = models.CharField(max_length=100,db_column='Apps_State_Code',blank= True, null = True,)
    active = models.BooleanField(default=True,db_column="Active")

    class Meta:
        db_table = "State"
