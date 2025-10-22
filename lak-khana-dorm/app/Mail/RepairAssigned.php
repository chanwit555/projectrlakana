<?php

namespace App\Mail;

use Illuminate\Bus\Queueable;
use Illuminate\Mail\Mailable;
use Illuminate\Queue\SerializesModels;

class RepairAssigned extends Mailable
{
    use Queueable, SerializesModels;

    public $repairDetails;

    public function __construct($repairDetails)
    {
        $this->repairDetails = $repairDetails;
    }

    public function build()
    {
        return $this->subject('Repair Assignment Notification')
                    ->view('mail.repair_assigned')
                    ->with([
                        'repairDetails' => $this->repairDetails
                    ]);
    }
}
