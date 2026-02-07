from django.db import models

class SustainableFabric(models.Model):
    id = models.AutoField(primary_key=True, db_column='Id')
    su_fabric_code = models.CharField(max_length = 15 ,unique = True, db_column='Su_Fabric_Code')
    code_id = models.IntegerField(db_column='Code_Id')
    su_fabric_name = models.CharField(max_length=100,db_column="Su_Fabric_Name")
    # created_by = models.ForeignKey(Employee, on_delete = models.CASCADE,db_column="CreatedBy", related_name="buyer_c")
    created_at = models.DateTimeField(auto_now_add=True,db_column="CreatedAt" ,null=True)
    # modified_by = models.ForeignKey(Employee, on_delete = models.CASCADE,db_column="ModifiedBy", related_name="buyer_m")
    # modified_at = models.DateTimeField(auto_now_add=True,db_column="ModifiedAt",null=True)
    active = models.BooleanField(default=True,db_column = "Active")

    class Meta:
        db_table = "SustainableFabric"