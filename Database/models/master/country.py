from django.db import models

class Country(models.Model):
    id = models.AutoField(primary_key=True,db_column="Id")
    code_id = models.IntegerField(db_column="Code_Id")
    country_code = models.CharField(max_length=50,db_column="Country_Code",unique=True)
    auto_country_code = models.CharField(max_length = 150 , db_column = "Auto_Country_Code", unique=True)
    country_name = models.CharField(max_length=100,db_column='Country_Name')
    apps_country_code = models.CharField(max_length=100,db_column='Apps_Country_Code',blank= True, null = True,)
    active = models.BooleanField(default=True,db_column="Active")

    class Meta:
        db_table = "Country"