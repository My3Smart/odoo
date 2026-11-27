=============================
**Sale Order Type Pre Order**
=============================

**Description**
***************
* This module provide sale order with pre-order type.

**Authors**
***********
* BizzAppDev Systems Pvt. Ltd

**Installation**
****************
* Under applications, the application bad_sale_order_type_pre_order can be installed/uninstalled.

**Configuration**
*****************
* #N/A

**Usage**
*********
* #T7005 - RKP:
   - Added a new 'Sale Order Type Pre Order' module.
   - Added a validation while validate the picking if the related sale order's type is pre-order and pre-payment is not done.
   - Inherit selection field **Order Type** on sale order and add new option **Pre Order**.
   - Added New filters of 'Pre Order' on the Quotation and Sales order.
   - Added html documentation
* #T8845 - KAG:
   - Migration to 18.0

**Bug Tracker**
***************
* Do not contact contributors directly about support or help with technical issues.

**Credits**
***********
* #N/A

**Known issues/Roadmap**
************************
* #N/A

**Changelog**
*************
* 30-11-2023 - T7005 - RKP - A2Z - bad_sale_order_type_pre_order
* 30-12-2024 - T8845 - KAG - A2Z - Migrate bad_sale_order_type_pre_order to v18
