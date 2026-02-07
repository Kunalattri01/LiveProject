from django.db import models 
from Database.models import *

class Mails(models.Model):
    
    id = models.AutoField(db_column="Id",primary_key=True)
    buyer_code = models.ForeignKey(Buyer_Mt,on_delete=models.CASCADE,db_column='Buyer_Code',to_field='buyer_code')
    app_buyer_code = models.ForeignKey(Buyer_Mt,on_delete=models.CASCADE,db_column='App_Buyer_Code',to_field='app_buyer_code',related_name='mails_app_buyer')
    order_group = models.ForeignKey(OrderGroup,on_delete=models.CASCADE,db_column='Order_Group',to_field='order_group_code',null=True,blank=True)
    
    merchant_head = models.CharField(max_length=100,db_column='Merchant_Head')
    merchant_name = models.CharField(max_length=100,db_column='Merchant_Name')
    fabric_head = models.CharField(max_length=100,db_column='Fabric_Head',null=True,blank=True)
    fabric_merchant = models.CharField(max_length=100,db_column='Fabric_Merchant',null=True,blank=True)
    
    mail_to = models.TextField(db_column='Mail_To')
    mail_cc = models.TextField(db_column="Mail_CC",null=True,blank=True)
    status = models.BooleanField(db_column="Status",default=1)
    merchant_id = models.ForeignKey(Employee,on_delete=models.CASCADE,db_column='Merchant_ID',to_field='empcode')
    
    fabric_head_mail = models.TextField(db_column="Fabric_Head_Mail",null=True,blank=True)
    fabric_merch_mail = models.TextField(db_column="Fabric_Merch_Mail",null=True,blank=True)
    pttrn_master_mail = models.TextField(db_column="PTTRN_Master_Mail",null=True,blank=True)
    QA_tech_mail = models.TextField(db_column="QA_Tech_Mail",null=True,blank=True)
    accessories_mail = models.TextField(db_column="Accessories_Mail",null=True,blank=True)
    smpl_manager_mail = models.TextField(db_column="Smpl_Manager_Mail",null=True,blank=True)
    tech_manager_mail = models.TextField(db_column="Tech_Manager_Mail",null=True,blank=True)
    Rnd_technician_mail = models.TextField(db_column="Rnd_Technician_Mail",null=True,blank=True)
    Rnd_GM_Mail = models.TextField(db_column="Rnd_GM_Mail",null=True,blank=True)
    lab_mail = models.TextField(db_column="Lab_Mail",null=True,blank=True)
    
    merchant_head_mail = models.TextField(db_column='Merchant_Head_Mail',null=True,blank=True)
    accessory_head = models.CharField(max_length=100,db_column='Accessory_Head',null=True,blank=True)
    accessory_merchant = models.CharField(max_length=100,db_column='Accessory_Merchant',null=True,blank=True)
    accessory_head_mail = models.TextField(db_column='Accessory_Head_Mail',null=True,blank=True)
    ppc_head = models.CharField(max_length=100,db_column='PPC_Head',null=True,blank=True)
    ppc_merchant = models.CharField(max_length=100,db_column='PPC_Merch',null=True,blank=True)
    Rnd_head = models.CharField(max_length=100,db_column='Rnd_Head',null=True,blank=True)
    cutting_head = models.CharField(max_length=100,db_column='Cutting_Head',null=True,blank=True)
    cutting_head_mail = models.TextField(db_column='Cutting_Head_Mail',null=True,blank=True)
    merchant_head_erp = models.CharField(max_length=100,db_column='Merchant_Head_Erp',null=True,blank=True)
    shipping_account_holder = models.CharField(max_length=100,db_column='Shipping_Account_Holder',null=True,blank=True)
    shipping_account_holder_mail = models.TextField(db_column='Shipping_Account_Holder_Name',null=True,blank=True)
    senior_merchant_mail = models.TextField(db_column='Senior_Merchant_Mail',null=True,blank=True)
    assist_mail = models.TextField(db_column='Assist_Mail',null=True,blank=True)
    
    class Meta:
        db_table = 'Mails_Mt'
        
    # ===================== [ future possibility ] ========================    
    
    # group_code = models.CharField(max_length=100,db_column="Group_Code")
    # merchant_head_code = 
    # tech_manager_code =
    # merchant_code = 
    # fabric_head_code =
    # qa_tech_code =
    # pattern_master_code = 
    
    
    
    
    
    
    

    
    
    
    