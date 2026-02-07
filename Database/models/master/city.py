from django.db import models
from Database.models import Country , State

class City(models.Model):
    id = models.AutoField(primary_key=True,db_column="Id")
    code_id = models.IntegerField(db_column='Code_Id')
    city_code = models.CharField(max_length=15,db_column="City_Code",unique=True)
    city_name = models.CharField(max_length=100,db_column='City_Name')
    state_code = models.ForeignKey(State,on_delete=models.CASCADE,db_column="State_Code",to_field="auto_state_code")
    country_code = models.ForeignKey(Country, on_delete = models.CASCADE , db_column = "Country_Code" , to_field="auto_country_code")
    apps_city_code = models.CharField(max_length=100,db_column='Apps_City_Code',blank= True, null = True,)
    active = models.BooleanField(default=True,db_column="Active")

    class Meta:
        db_table = "City"
