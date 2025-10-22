<h1>Repair Assignment Notification</h1>
<p>รายละเอียดใบแจ้งซ่อม</p>
 
<p><strong>Repair ID:</strong> {{ $repairDetails->id }}</p>
<p><strong>ประเภทอุปกรณ์:</strong> {{ $repairDetails->eq_name }}</p>
<p><strong>ชื่ออุปกรณ์:</strong> {{ $repairDetails->r_name }}</p>
<p><strong>หมายเลขเครื่อง:</strong> {{ $repairDetails->r_serialnumber }}</p>
<p><strong>สาเหตุ:</strong> {{ $repairDetails->r_detail }}</p>
<p><strong>ผู้แจ้งซ่อม:</strong> {{ $repairDetails->firstname }} {{ $repairDetails->lastname }}</p>
<p><strong>สถานที่แจ้งซ่อม:</strong> {{ $repairDetails->build_name }} ชั้น {{ $repairDetails->floor }} ห้อง {{ $repairDetails->room }}</p>
<p><strong>หัวหน้าที่มอบหมาย:</strong> {{ $repairDetails->head_firstname }}  {{ $repairDetails->head_lastname }}</p>
<p><strong>ช่างที่ได้รับมอบหมาย:</strong> {{ $repairDetails->technician_firstname }} {{ $repairDetails->technician_lastname }}</p>
<p><strong>สถานะ:</strong> {{ $repairDetails->s_status }}</p>
<p><strong>วันที่แจ้งซ่อม:</strong> {{ $repairDetails->r_date }}</p>
