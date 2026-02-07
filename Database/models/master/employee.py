from django.db import models
from Database.models import *

class Employee(models.Model):
    id = models.AutoField(primary_key=True, db_column='Id')
    codeid = models.IntegerField(db_column='CodeId')
    empcode = models.CharField(max_length = 15 ,unique = True, db_column='EmpCode')
    password = models.CharField(max_length=128, db_column='Password')
    empname = models.CharField(max_length=100, db_column="EmpName" ) 
    emp_email = models.EmailField(max_length=255, db_column="Emp_Email")
    emp_address = models.CharField(max_length=100 , db_column='Employee_Address')
    emp_address1 = models.CharField(max_length=100 , db_column='Employee_Address1',null=True,blank=True) 
    emp_unit = models.ForeignKey(Unit , on_delete=models.CASCADE , db_column = "Employee_Unit" ,blank=True, null=True ,to_field="unit_code")
    emp_dept = models.ForeignKey(Department, on_delete=models.CASCADE, db_column="Employee_Department" , to_field="dept_code", blank=True, null=True)
    emp_sub_dept = models.ForeignKey(SubDepartment , on_delete=models.CASCADE , db_column="Employee_Sub_Dept", to_field="sub_dept_code", blank=True, null=True)
    emp_desg = models.ForeignKey(Designation , on_delete=models.CASCADE , db_column="Employee_Designation", to_field="desg_code", blank=True, null=True)
    dgm = models.BooleanField(db_column='DGM',default=False)
    active = models.BooleanField(default=True, db_column='Active')
    p_empcode = models.IntegerField(db_column='P_EMPCode',null=True,blank=True)
    ext_link_rights = models.BooleanField(db_column="Ext_Link_Rights",default=False)
    # Apps_User_Name = 
    
    class Meta:
        db_table = 'EmployeeDetails'