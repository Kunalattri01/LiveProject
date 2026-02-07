from django.db import models

class FabricApproval(models.Model):
    id = models.AutoField(primary_key=True ,db_column="Id")