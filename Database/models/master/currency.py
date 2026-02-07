from django.db import models

class Currency(models.Model):
    id = models.AutoField(db_column="Id", primary_key=True) 
    code_id = models.IntegerField(db_column="Code_Id")
    currency_code = models.CharField(max_length=50, db_column="Currency_Code",unique=True)
    auto_currency_code = models.CharField(max_length=150,db_column="Auto_Currency_Code",unique=True)
    currency_name = models.CharField(max_length=150, db_column="Currency_Name")
    active = models.BooleanField(default=True, db_column="Active")

    class Meta:
        db_table = "Currency"
