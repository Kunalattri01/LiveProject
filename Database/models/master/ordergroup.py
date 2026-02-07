from django.db import models

class OrderGroup(models.Model):
    id = models.AutoField(db_column="Id",primary_key=True)
    code_id = models.IntegerField(db_column="Code_Id")
    order_group_code = models.CharField(max_length=100,unique=True,db_column="Order_Group_Code")
    order_group_name = models.CharField(max_length=150,db_column="Order_Group_Name")
    active = models.BooleanField(default=True,db_column="Active")

    class Meta:
        db_table="OrderGroup"