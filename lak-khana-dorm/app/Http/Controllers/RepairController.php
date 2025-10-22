<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Auth;
use Illuminate\Support\Facades\Mail;
use App\Mail\RepairAssigned;
use App\Models\Repair;

class RepairController extends Controller
{
    public function assignWork(Request $request)
    {
        try {
            $technicianId = $request->input('technician_id');
            $repairId = $request->input('repair_id');

            $repair = Repair::findOrFail($repairId);
            $repair->technician_id = $technicianId;
            $repair->s_id = 2; 
            $repair->head_id = Auth::id(); 
            $repair->save();

            $repairDetails = Repair::select(
                'repair.*',
                'users.firstname',
                'users.lastname',
                'technician.email AS technician_email',
                'head.email AS head_email',
                'equipment.eq_name',
                'building.build_name',
                'status.s_status',
                'technician.firstname AS technician_firstname',
                'technician.lastname AS technician_lastname',
                'head.firstname AS head_firstname',
                'head.lastname AS head_lastname'
            )
            ->join('users', 'repair.u_id', '=', 'users.id')
            ->join('equipment', 'repair.eq_id', '=', 'equipment.id')
            ->join('building', 'repair.build_id', '=', 'building.id')
            ->join('status', 'repair.s_id', '=', 'status.id')
            ->leftJoin('users AS technician', 'repair.technician_id', '=', 'technician.id')
            ->leftJoin('users AS head', 'repair.head_id', '=', 'head.id')
            ->where('repair.id', '=', $repairId)
            ->first();

            // Determine recipient: prefer assigned technician, then head, then fallback
            $recipientEmail = null;
            if (!empty($repairDetails->technician_email)) {
                $recipientEmail = $repairDetails->technician_email;
            } elseif (!empty($repairDetails->head_email)) {
                $recipientEmail = $repairDetails->head_email;
            } else {
                $recipientEmail = 'waiyawootlove@gmail.com';
            }

            // Send email with detailed data to the chosen recipient
            Mail::to($recipientEmail)->send(new RepairAssigned($repairDetails));

            return redirect(url('managers/repair'))->with('success', 'มอบหมายช่างเรียบร้อยแล้ว!');
        } catch (\Exception $e) {
            return redirect()->back()->with('error', 'เกิดข้อผิดพลาดในการมอบหมายงาน: ' . $e->getMessage());
        }
    }
}
