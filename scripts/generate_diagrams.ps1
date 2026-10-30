# Generate Professional Diagram Images for DentCare SRS Document
Add-Type -AssemblyName System.Drawing

$outputDir = Join-Path (Get-Location) "docs\diagrams"
if (-not (Test-Path $outputDir)) {
    New-Item -ItemType Directory -Force -Path $outputDir | Out-Null
}

function New-Canvas ($w, $h, $bgHex="#FFFFFF") {
    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $bgColor = [System.Drawing.ColorTranslator]::FromHtml($bgHex)
    $g.Clear($bgColor)
    return @{ Bitmap = $bmp; Graphics = $g; Width = $w; Height = $h }
}

function Draw-RoundedRect ($g, $x, $y, $w, $h, $r, $fillColor, $strokeColor, $strokeW=1) {
    $path = New-Object System.Drawing.Drawing2D.GraphicsPath
    $d = $r * 2
    $path.AddArc($x, $y, $d, $d, 180, 90)
    $path.AddArc($x + $w - $d, $y, $d, $d, 270, 90)
    $path.AddArc($x + $w - $d, $y + $h - $d, $d, $d, 0, 90)
    $path.AddArc($x, $y + $h - $d, $d, $d, 90, 90)
    $path.CloseFigure()
    
    if ($fillColor) {
        $brush = New-Object System.Drawing.SolidBrush([System.Drawing.ColorTranslator]::FromHtml($fillColor))
        $g.FillPath($brush, $path)
        $brush.Dispose()
    }
    if ($strokeColor -and $strokeW -gt 0) {
        $pen = New-Object System.Drawing.Pen([System.Drawing.ColorTranslator]::FromHtml($strokeColor), $strokeW)
        $g.DrawPath($pen, $path)
        $pen.Dispose()
    }
    $path.Dispose()
}

function Draw-Arrow ($g, $x1, $y1, $x2, $y2, $colorHex="#475569", $thickness=2, $dashStyle="Solid") {
    $pen = New-Object System.Drawing.Pen([System.Drawing.ColorTranslator]::FromHtml($colorHex), $thickness)
    if ($dashStyle -eq "Dash") {
        $pen.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
    }
    $cap = New-Object System.Drawing.Drawing2D.AdjustableArrowCap(5, 5, $true)
    $pen.CustomEndCap = $cap
    $g.DrawLine($pen, [float]$x1, [float]$y1, [float]$x2, [float]$y2)
    $cap.Dispose()
    $pen.Dispose()
}

function Draw-TextCenter ($g, $text, $fontFamily, $size, $isBold, $colorHex, $x, $y, $w, $h) {
    $style = if ($isBold) { [System.Drawing.FontStyle]::Bold } else { [System.Drawing.FontStyle]::Regular }
    $font = New-Object System.Drawing.Font($fontFamily, $size, $style)
    $brush = New-Object System.Drawing.SolidBrush([System.Drawing.ColorTranslator]::FromHtml($colorHex))
    $format = New-Object System.Drawing.StringFormat
    $format.Alignment = [System.Drawing.StringAlignment]::Center
    $format.LineAlignment = [System.Drawing.StringAlignment]::Center
    $rect = New-Object System.Drawing.RectangleF($x, $y, $w, $h)
    $g.DrawString($text, $font, $brush, $rect, $format)
    $format.Dispose()
    $brush.Dispose()
    $font.Dispose()
}

function Draw-TextLeft ($g, $text, $fontFamily, $size, $isBold, $colorHex, $x, $y, $w, $h) {
    $style = if ($isBold) { [System.Drawing.FontStyle]::Bold } else { [System.Drawing.FontStyle]::Regular }
    $font = New-Object System.Drawing.Font($fontFamily, $size, $style)
    $brush = New-Object System.Drawing.SolidBrush([System.Drawing.ColorTranslator]::FromHtml($colorHex))
    $format = New-Object System.Drawing.StringFormat
    $format.Alignment = [System.Drawing.StringAlignment]::Near
    $format.LineAlignment = [System.Drawing.StringAlignment]::Center
    $rect = New-Object System.Drawing.RectangleF($x, $y, $w, $h)
    $g.DrawString($text, $font, $brush, $rect, $format)
    $format.Dispose()
    $brush.Dispose()
    $font.Dispose()
}

# ==============================================================================
# 1. DIAGRAM: 3-TIER SYSTEM ARCHITECTURE
# ==============================================================================
Write-Host "Rendering 1. 3-Tier System Architecture..."
$c = New-Canvas 1200 800 "#F8FAFC"
$g = $c.Graphics

# Header Banner
Draw-RoundedRect $g 30 20 1140 60 8 "#0F172A" "#0F172A" 1
Draw-TextCenter $g "DentCare (PTUT-PRJ-060) - 3-Tier Decoupled Cloud Architecture" "Arial" 16 $true "#FFFFFF" 30 20 1140 60

# Tier 1: Presentation Layer
Draw-RoundedRect $g 30 100 1140 160 10 "#FFFFFF" "#94A3B8" 2
Draw-RoundedRect $g 50 115 280 32 6 "#0284C7" "#0284C7" 1
Draw-TextCenter $g "TIER 1: PRESENTATION LAYER (CLIENT)" "Arial" 10 $true "#FFFFFF" 50 115 280 32

$clients = @(
    @{ Name="Dentist Chairside Workstation"; Sub="React 18 SPA, Vite, Chart.js, FDI Tooth Chart"; X=60; Color="#E0F2FE"; Border="#0284C7" },
    @{ Name="Reception Desk Terminal"; Sub="Intake Forms, Appointment Calendar, Ledger"; X=430; Color="#E0F2FE"; Border="#0284C7" },
    @{ Name="Patient Mobile Browser"; Sub="Responsive Portal, View History, Bookings"; X=800; Color="#E0F2FE"; Border="#0284C7" }
)
foreach ($cl in $clients) {
    Draw-RoundedRect $g $cl.X 160 340 85 8 $cl.Color $cl.Border 1
    Draw-TextCenter $g $cl.Name "Arial" 11 $true "#0369A1" $cl.X 168 340 28
    Draw-TextCenter $g $cl.Sub "Arial" 9 $false "#475569" $cl.X 198 340 40
}

# Network Bus 1
Draw-Arrow $g 600 260 600 305 "#0284C7" 3 "Solid"
Draw-RoundedRect $g 420 270 360 26 4 "#F1F5F9" "#CBD5E1" 1
Draw-TextCenter $g "HTTPS (TLS 1.3) / JSON Payloads + Bearer JWT Token" "Arial" 9 $true "#0F172A" 420 270 360 26

# Tier 2: Application Layer
Draw-RoundedRect $g 30 310 1140 250 10 "#FFFFFF" "#94A3B8" 2
Draw-RoundedRect $g 50 325 320 32 6 "#0D9488" "#0D9488" 1
Draw-TextCenter $g "TIER 2: APPLICATION & REST API LAYER (EXPRESS.JS)" "Arial" 10 $true "#FFFFFF" 50 325 320 32

# Middleware Bar
Draw-RoundedRect $g 50 368 1100 32 6 "#F0FDFA" "#0D9488" 1
Draw-TextCenter $g "Security & Utility Middleware: Helmet, CORS, Morgan Logger, Bcrypt Salt 12, JWT Verify, Multer Multipart Streaming" "Arial" 9 $true "#0F766E" 50 368 1100 32

# Micro-Services / Domain Modules
$services = @(
    @{ Name="Auth & RBAC Service"; Desc="Bcrypt Hash, JWT Mint, Role Guard (Admin, Dentist, Rec, Pat)"; X=50; Color="#F0FDF4"; Border="#16A34A" },
    @{ Name="Patient & Dental EHR"; Desc="Demographic Profile, Allergies, FDI Tooth Treatment History"; X=275; Color="#F0FDF4"; Border="#16A34A" },
    @{ Name="Scheduling Engine"; Desc="Temporal Conflict Validation, Slot Reservation Engine"; X=500; Color="#F0FDF4"; Border="#16A34A" },
    @{ Name="X-Ray Vault Pipeline"; Desc="Multer Ingestion, Lightbox Viewer, File Deduplication"; X=725; Color="#F0FDF4"; Border="#16A34A" },
    @{ Name="AI & Financial Engine"; Desc="Gemini 1.5 Flash Triage, Invoice Math, Tax/Discount"; X=950; Color="#F0FDF4"; Border="#16A34A" }
)
foreach ($s in $services) {
    Draw-RoundedRect $g $s.X 415 200 125 8 $s.Color $s.Border 1
    Draw-TextCenter $g $s.Name "Arial" 10 $true "#15803D" $s.X 422 200 28
    Draw-TextCenter $g $s.Desc "Arial" 8 $false "#334155" $s.X 452 200 80
}

# Network Bus 2
Draw-Arrow $g 600 560 600 605 "#0D9488" 3 "Solid"
Draw-RoundedRect $g 440 570 320 26 4 "#F1F5F9" "#CBD5E1" 1
Draw-TextCenter $g "Mongoose ODM Driver / TLS Encrypted Connection Pool" "Arial" 9 $true "#0F172A" 440 570 320 26

# Tier 3: Data Persistence Layer
Draw-RoundedRect $g 30 610 1140 160 10 "#FFFFFF" "#94A3B8" 2
Draw-RoundedRect $g 50 625 340 32 6 "#4F46E5" "#4F46E5" 1
Draw-TextCenter $g "TIER 3: DATA PERSISTENCE & STORAGE (MONGODB ATLAS)" "Arial" 10 $true "#FFFFFF" 50 625 340 32

$dbs = @(
    @{ Name="users"; Desc="Compound Email Index, Password Hash, Roles"; X=50; Color="#EEF2FF"; Border="#6366F1" },
    @{ Name="patients"; Desc="Full-Text Substring Index (Name, Phone, Email)"; X=275; Color="#EEF2FF"; Border="#6366F1" },
    @{ Name="appointments"; Desc="Compound Index {dentist: 1, date: 1} Conflict Safe"; X=500; Color="#EEF2FF"; Border="#6366F1" },
    @{ Name="treatments"; Desc="Tooth Numbers (1-32), Cost, Prescriptions"; X=725; Color="#EEF2FF"; Border="#6366F1" },
    @{ Name="xrays / invoices"; Desc="Radiograph Metadata & Sequential INV Numbers"; X=950; Color="#EEF2FF"; Border="#6366F1" }
)
foreach ($db in $dbs) {
    Draw-RoundedRect $g $db.X 670 200 85 8 $db.Color $db.Border 1
    Draw-TextCenter $g $db.Name "Arial" 11 $true "#4338CA" $db.X 678 200 25
    Draw-TextCenter $g $db.Desc "Arial" 8 $false "#475569" $db.X 705 200 45
}

$c.Bitmap.Save("$outputDir\architecture.png", [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$c.Bitmap.Dispose()

# ==============================================================================
# 2. DIAGRAM: SYSTEM USE CASE (UML)
# ==============================================================================
Write-Host "Rendering 2. System Use Case Diagram..."
$c = New-Canvas 1200 820 "#F8FAFC"
$g = $c.Graphics

# Header
Draw-RoundedRect $g 30 20 1140 50 8 "#0F172A" "#0F172A" 1
Draw-TextCenter $g "DentCare System - Unified Modeling Language (UML) Use Case Diagram" "Arial" 15 $true "#FFFFFF" 30 20 1140 50

# System Boundary Box
Draw-RoundedRect $g 300 90 600 700 12 "#FFFFFF" "#0284C7" 2
Draw-TextCenter $g "System Boundary: DentCare Dental Clinic Platform" "Arial" 12 $true "#0369A1" 300 100 600 30

# Use Cases (Ellipses/Rounded Rectangles in Center)
$usecases = @(
    @{ Id="UC-01"; Title="Authenticate & Manage RBAC"; Y=145 },
    @{ Id="UC-02"; Title="Register & Manage Patient EHR"; Y=210 },
    @{ Id="UC-03"; Title="Book Conflict-Free Appointment"; Y=275 },
    @{ Id="UC-04"; Title="Record Dental Treatment (Teeth #1-32)"; Y=340 },
    @{ Id="UC-05"; Title="Upload & Inspect Radiographs (X-Ray Vault)"; Y=405 },
    @{ Id="UC-06"; Title="AI Clinical Consult & X-Ray Triage"; Y=470 },
    @{ Id="UC-07"; Title="Generate Invoices & Process Payments"; Y=535 },
    @{ Id="UC-08"; Title="Review Executive Analytics & Trends"; Y=600 },
    @{ Id="UC-09"; Title="Patient Portal (View Care History & Bookings)"; Y=665 }
)

foreach ($uc in $usecases) {
    Draw-RoundedRect $g 350 $uc.Y 500 50 25 "#F0F9FF" "#0284C7" 1
    Draw-TextCenter $g ("(" + $uc.Id + ")  " + $uc.Title) "Arial" 10 $true "#0369A1" 350 $uc.Y 500 50
}

# Left Actors: Administrator, Dentist, Receptionist
function Draw-Actor ($g, $x, $y, $name, $roleColor="#0F172A") {
    # Head
    $pen = New-Object System.Drawing.Pen([System.Drawing.ColorTranslator]::FromHtml($roleColor), 2)
    $g.DrawEllipse($pen, [float]($x - 15), [float]($y - 45), 30, 30)
    # Body
    $g.DrawLine($pen, [float]$x, [float]($y - 15), [float]$x, [float]($y + 25))
    # Arms
    $g.DrawLine($pen, [float]($x - 25), [float]$y, [float]($x + 25), [float]$y)
    # Legs
    $g.DrawLine($pen, [float]$x, [float]($y + 25), [float]($x - 20), [float]($y + 55))
    $g.DrawLine($pen, [float]$x, [float]($y + 25), [float]($x + 20), [float]($y + 55))
    $pen.Dispose()
    # Name Tag
    Draw-RoundedRect $g ($x - 65) ($y + 65) 130 24 4 "#F1F5F9" "#94A3B8" 1
    Draw-TextCenter $g $name "Arial" 9 $true $roleColor ($x - 65) ($y + 65) 130 24
}

Draw-Actor $g 120 180 "Administrator" "#B91C1C"
Draw-Actor $g 120 370 "Dentist" "#0D9488"
Draw-Actor $g 120 560 "Receptionist" "#D97706"
Draw-Actor $g 1050 400 "Patient" "#4F46E5"

# Association Lines (Admin)
Draw-Arrow $g 185 180 350 170 "#B91C1C" 1 "Dash"
Draw-Arrow $g 185 190 350 625 "#B91C1C" 1 "Dash"

# Association Lines (Dentist)
Draw-Arrow $g 185 360 350 235 "#0D9488" 1 "Solid"
Draw-Arrow $g 185 370 350 300 "#0D9488" 1 "Solid"
Draw-Arrow $g 185 380 350 365 "#0D9488" 1 "Solid"
Draw-Arrow $g 185 390 350 430 "#0D9488" 1 "Solid"
Draw-Arrow $g 185 400 350 495 "#0D9488" 1 "Solid"

# Association Lines (Receptionist)
Draw-Arrow $g 185 540 350 235 "#D97706" 1 "Solid"
Draw-Arrow $g 185 550 350 300 "#D97706" 1 "Solid"
Draw-Arrow $g 185 560 350 560 "#D97706" 1 "Solid"

# Association Lines (Patient)
Draw-Arrow $g 980 400 850 300 "#4F46E5" 1 "Solid"
Draw-Arrow $g 980 410 850 690 "#4F46E5" 1 "Solid"

$c.Bitmap.Save("$outputDir\usecase.png", [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$c.Bitmap.Dispose()

# ==============================================================================
# 3. DIAGRAM: DATA FLOW DIAGRAM (DFD LEVEL 0 CONTEXT)
# ==============================================================================
Write-Host "Rendering 3. DFD Level 0 Context Diagram..."
$c = New-Canvas 1200 680 "#F8FAFC"
$g = $c.Graphics

# Header
Draw-RoundedRect $g 30 20 1140 50 8 "#0F172A" "#0F172A" 1
Draw-TextCenter $g "DentCare – Data Flow Diagram (DFD) Level 0: Context Level" "Arial" 15 $true "#FFFFFF" 30 20 1140 50

# Central Process Bubble: 0.0 DentCare
Draw-RoundedRect $g 450 240 300 180 90 "#F0FDF4" "#16A34A" 3
Draw-TextCenter $g "0.0`nDentCare Dental Clinic`nManagement System" "Arial" 14 $true "#15803D" 450 240 300 180

# External Entity: Clinic Staff (Left)
Draw-RoundedRect $g 50 240 220 180 8 "#FFFFFF" "#0284C7" 2
Draw-TextCenter $g "EXTERNAL ENTITY:`nClinic Staff`n(Dentist, Receptionist, Admin)" "Arial" 11 $true "#0369A1" 50 240 220 180

# External Entity: Patient (Right)
Draw-RoundedRect $g 930 240 220 180 8 "#FFFFFF" "#4F46E5" 2
Draw-TextCenter $g "EXTERNAL ENTITY:`nPatient`n(Client / Care Recipient)" "Arial" 11 $true "#4338CA" 930 240 220 180

# External Entity: Gemini AI (Top)
Draw-RoundedRect $g 475 90 250 80 8 "#FFFFFF" "#9333EA" 2
Draw-TextCenter $g "EXTERNAL SERVICE:`nGoogle Gemini 1.5 Flash API" "Arial" 10 $true "#7E22CE" 475 90 250 80

# External Entity: SMS/WhatsApp Relay (Bottom)
Draw-RoundedRect $g 475 490 250 80 8 "#FFFFFF" "#D97706" 2
Draw-TextCenter $g "EXTERNAL SERVICE:`nSMS & WhatsApp Notification Relay" "Arial" 10 $true "#B45309" 475 490 250 80

# Arrows & Labels: Staff <-> System
Draw-Arrow $g 270 290 450 290 "#0284C7" 2 "Solid"
Draw-TextCenter $g "Credentials, EHR Data, Bookings, X-Rays" "Arial" 8 $true "#0369A1" 270 268 180 20

Draw-Arrow $g 450 360 270 360 "#15803D" 2 "Solid"
Draw-TextCenter $g "Analytics, Confirmed Schedules, Invoices" "Arial" 8 $true "#15803D" 270 365 180 20

# Arrows & Labels: System <-> Patient
Draw-Arrow $g 930 290 750 290 "#4F46E5" 2 "Solid"
Draw-TextCenter $g "Appointment Requests, Profile Info" "Arial" 8 $true "#4338CA" 750 268 180 20

Draw-Arrow $g 750 360 930 360 "#15803D" 2 "Solid"
Draw-TextCenter $g "Visit Confirmations, Care History, Billing" "Arial" 8 $true "#15803D" 750 365 180 20

# Arrows & Labels: System <-> Gemini AI
Draw-Arrow $g 560 240 560 170 "#9333EA" 2 "Solid"
Draw-TextCenter $g "Clinical Symptoms & X-Ray Metas" "Arial" 8 $true "#7E22CE" 340 195 210 20

Draw-Arrow $g 640 170 640 240 "#15803D" 2 "Solid"
Draw-TextCenter $g "Triage Differentials & Guidance" "Arial" 8 $true "#15803D" 650 195 210 20

# Arrows & Labels: System <-> SMS/WhatsApp Relay
Draw-Arrow $g 600 420 600 490 "#D97706" 2 "Solid"
Draw-TextCenter $g "Automated Reminder Payloads & Alerts" "Arial" 8 $true "#B45309" 610 445 220 20

$c.Bitmap.Save("$outputDir\dfd_level0_context.png", [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$c.Bitmap.Dispose()

# ==============================================================================
# 4. DIAGRAM: DATA FLOW DIAGRAM (DFD LEVEL 1)
# ==============================================================================
Write-Host "Rendering 4. DFD Level 1 Decomposition Diagram..."
$c = New-Canvas 1200 820 "#F8FAFC"
$g = $c.Graphics

# Header
Draw-RoundedRect $g 30 20 1140 50 8 "#0F172A" "#0F172A" 1
Draw-TextCenter $g "DentCare – Data Flow Diagram (DFD) Level 1: Functional Decomposition" "Arial" 15 $true "#FFFFFF" 30 20 1140 50

# Processes (Bubbles)
$processes = @(
    @{ Id="1.0"; Title="Authentication & RBAC"; X=80; Y=110 },
    @{ Id="2.0"; Title="Patient Intake & EHR"; X=80; Y=230 },
    @{ Id="3.0"; Title="Conflict-Free Scheduling"; X=80; Y=350 },
    @{ Id="4.0"; Title="Clinical Treatment Tracker"; X=80; Y=470 },
    @{ Id="5.0"; Title="X-Ray Vault & Radiographs"; X=80; Y=590 },
    @{ Id="6.0"; Title="Financial Billing & Invoices"; X=80; Y=710 }
)
foreach ($p in $processes) {
    Draw-RoundedRect $g $p.X $p.Y 320 65 32 "#F0F9FF" "#0284C7" 2
    Draw-TextCenter $g ($p.Id + " " + $p.Title) "Arial" 11 $true "#0369A1" $p.X $p.Y 320 65
}

# Data Stores (Right Side: Open Ended Cylindrical/Boxes)
$stores = @(
    @{ Id="D1"; Name="Users Store (Auth Credentials)"; Y=115 },
    @{ Id="D2"; Name="Patients Store (EHR / Allergies)"; Y=235 },
    @{ Id="D3"; Name="Appointments Store (Schedules)"; Y=355 },
    @{ Id="D4"; Name="Treatments Store (Procedures)"; Y=475 },
    @{ Id="D5"; Name="Radiographs Vault (Media & DB)"; Y=595 },
    @{ Id="D6"; Name="Invoices Store (Ledger & Billing)"; Y=715 }
)
foreach ($st in $stores) {
    Draw-RoundedRect $g 750 $st.Y 380 55 6 "#FEF3C7" "#D97706" 1
    Draw-RoundedRect $g 750 $st.Y 55 55 6 "#FDE68A" "#D97706" 1
    Draw-TextCenter $g $st.Id "Arial" 11 $true "#92400E" 750 $st.Y 55 55
    Draw-TextCenter $g $st.Name "Arial" 10 $true "#78350F" 810 $st.Y 310 55
}

# Connectors between Processes and Stores
for ($i = 0; $i -lt 6; $i++) {
    $py = $processes[$i].Y + 32
    $sy = $stores[$i].Y + 27
    Draw-Arrow $g 400 $py 750 $sy "#0284C7" 2 "Solid"
}

# Annotations on arrows
Draw-TextCenter $g "Hashed Credentials & Roles" "Arial" 8 $true "#475569" 420 120 300 20
Draw-TextCenter $g "Demographics, Allergies & History" "Arial" 8 $true "#475569" 420 240 300 20
Draw-TextCenter $g "Temporal Slot Allocation & Conflict Check" "Arial" 8 $true "#475569" 420 360 300 20
Draw-TextCenter $g "Teeth #1-32, Diagnoses & Medications" "Arial" 8 $true "#475569" 420 480 300 20
Draw-TextCenter $g "Image File Path, Modality & Radiologist Notes" "Arial" 8 $true "#475569" 420 600 300 20
Draw-TextCenter $g "Sequential INV Numbers, Subtotals & Tax" "Arial" 8 $true "#475569" 420 720 300 20

$c.Bitmap.Save("$outputDir\dfd_level1.png", [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$c.Bitmap.Dispose()

# ==============================================================================
# 5. DIAGRAM: ENTITY RELATIONSHIP DIAGRAM (ERD)
# ==============================================================================
Write-Host "Rendering 5. Entity-Relationship Diagram (ERD)..."
$c = New-Canvas 1200 860 "#F8FAFC"
$g = $c.Graphics

# Header
Draw-RoundedRect $g 30 20 1140 50 8 "#0F172A" "#0F172A" 1
Draw-TextCenter $g "DentCare – Entity-Relationship Diagram (ERD) & Relational Schema" "Arial" 15 $true "#FFFFFF" 30 20 1140 50

# Entities:
# User (Top Left), Patient (Center Left), Appointment (Center Right)
# Treatment (Bottom Left), XRay (Bottom Center), Invoice (Bottom Right)

function Draw-EntityBox ($g, $x, $y, $w, $h, $name, $fields) {
    # Header
    Draw-RoundedRect $g $x $y $w 32 6 "#1E3A8A" "#1E3A8A" 1
    Draw-TextCenter $g $name "Arial" 11 $true "#FFFFFF" $x $y $w 32
    # Body
    Draw-RoundedRect $g $x ($y + 32) $w ($h - 32) 6 "#FFFFFF" "#94A3B8" 1
    $fy = $y + 38
    foreach ($f in $fields) {
        $color = if ($f.StartsWith("PK") -or $f.StartsWith("FK")) { "#1D4ED8" } else { "#334155" }
        $bold = if ($f.StartsWith("PK") -or $f.StartsWith("FK")) { $true } else { $false }
        Draw-TextLeft $g $f "Consolas" 8.5 $bold $color ($x + 10) $fy ($w - 20) 18
        $fy += 18
    }
}

$userFields = @("PK _id: ObjectId", "   name: String", "   email: String (UNIQUE)", "   password: String (Hash)", "   role: Enum[Admin,Dentist...]", "   phone: String", "   specialization: String", "   createdAt: Date")
Draw-EntityBox $g 50 100 280 200 "User" $userFields

$patientFields = @("PK _id: ObjectId", "   firstName: String", "   lastName: String", "   email: String", "   phone: String", "   dateOfBirth: Date", "   gender: Enum", "   bloodGroup: Enum", "   allergies: [String]", "   medicalHistory: String", "FK registeredBy: ObjectId")
Draw-EntityBox $g 50 350 280 250 "Patient" $patientFields

$appmtFields = @("PK _id: ObjectId", "FK patient: ObjectId", "FK dentist: ObjectId", "   date: Date", "   startTime: String", "   endTime: String", "   type: Enum[Routine,RC...]", "   status: Enum[Scheduled...]", "   notes: String", "FK createdBy: ObjectId")
Draw-EntityBox $g 460 100 280 230 "Appointment" $appmtFields

$treatFields = @("PK _id: ObjectId", "FK patient: ObjectId", "FK dentist: ObjectId", "FK appointment: ObjectId", "   teethNumbers: [Number]", "   procedure: String", "   diagnosis: String", "   cost: Number", "   status: Enum")
Draw-EntityBox $g 460 380 280 220 "Treatment" $treatFields

$xrayFields = @("PK _id: ObjectId", "FK patient: ObjectId", "FK uploadedBy: ObjectId", "   imageUrl: String", "   type: Enum[Panoramic...]", "   teethNumbers: [Number]", "   notes: String", "   findings: String", "   takenDate: Date")
Draw-EntityBox $g 870 100 280 230 "XRay" $xrayFields

$invFields = @("PK _id: ObjectId", "   invoiceNumber: String (UQ)", "FK patient: ObjectId", "FK treatments: [ObjectId]", "   subtotal: Number", "   tax: Number", "   discount: Number", "   totalAmount: Number", "   status: Enum[Paid,Unpaid]")
Draw-EntityBox $g 870 380 280 220 "Invoice" $invFields

# Relationships
# User (Dentist) -> Appointment (1:N)
Draw-Arrow $g 330 180 460 180 "#1E3A8A" 2 "Solid"
Draw-TextCenter $g "1 to N (Attends)" "Arial" 8 $true "#1E3A8A" 335 160 120 18

# Patient -> Appointment (1:N)
Draw-Arrow $g 240 350 460 270 "#1E3A8A" 2 "Solid"
Draw-TextCenter $g "1 to N (Books)" "Arial" 8 $true "#1E3A8A" 280 285 120 18

# Patient -> Treatment (1:N)
Draw-Arrow $g 330 460 460 460 "#1E3A8A" 2 "Solid"
Draw-TextCenter $g "1 to N (Receives)" "Arial" 8 $true "#1E3A8A" 335 440 120 18

# Appointment -> Treatment (1:N)
Draw-Arrow $g 600 330 600 380 "#1E3A8A" 2 "Solid"
Draw-TextCenter $g "1 to N (Logs)" "Arial" 8 $true "#1E3A8A" 605 345 90 18

# Patient -> XRay (1:N)
Draw-Arrow $g 330 400 870 200 "#1E3A8A" 2 "Solid"
Draw-TextCenter $g "1 to N (Vault Archives)" "Arial" 8 $true "#1E3A8A" 520 220 180 18

# Patient -> Invoice (1:N)
Draw-Arrow $g 330 520 870 490 "#1E3A8A" 2 "Solid"
Draw-TextCenter $g "1 to N (Billed)" "Arial" 8 $true "#1E3A8A" 560 510 120 18

# Treatment -> Invoice (N to 1)
Draw-Arrow $g 740 480 870 480 "#1E3A8A" 2 "Solid"
Draw-TextCenter $g "N to 1 (Itemized)" "Arial" 8 $true "#1E3A8A" 745 460 120 18

# Legend at Bottom
Draw-RoundedRect $g 50 630 1100 190 8 "#F1F5F9" "#CBD5E1" 1
Draw-TextLeft $g "Database Relational Cardinality & Integrity Specifications:" "Arial" 10 $true "#0F172A" 70 645 500 20
$legendItems = @(
    "• User -> Appointment: A dentist may have multiple scheduled appointments, but an appointment references exactly one attending dentist.",
    "• Patient -> Treatment: A patient possesses a longitudinal history of multiple treatments mapped to tooth numbers (1–32).",
    "• Patient -> XRay: A patient may possess multiple panoramic, periapical, and bitewing radiographs stored permanently in the digital vault.",
    "• Treatment -> Invoice: Multiple treatment line items can be consolidated into a single sequentially numbered invoice (INV-YYYYMMDD-XXXX).",
    "• Indexing Guarantee: MongoDB compound unique text indexes ensure sub-50ms patient lookups and eliminate duplicate booking collisions."
)
$ly = 675
foreach ($li in $legendItems) {
    Draw-TextLeft $g $li "Arial" 8.5 $false "#334155" 70 $ly 1050 18
    $ly += 22
}

$c.Bitmap.Save("$outputDir\erd.png", [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$c.Bitmap.Dispose()

# ==============================================================================
# 6. DIAGRAM: SYSTEM SEQUENCE DIAGRAM (APPOINTMENT CONFLICT RESOLUTION)
# ==============================================================================
Write-Host "Rendering 6. Sequence Diagram (Conflict-Free Scheduling)..."
$c = New-Canvas 1200 750 "#F8FAFC"
$g = $c.Graphics

# Header
Draw-RoundedRect $g 30 20 1140 50 8 "#0F172A" "#0F172A" 1
Draw-TextCenter $g "DentCare – System Sequence Diagram: Conflict-Free Scheduling Engine" "Arial" 15 $true "#FFFFFF" 30 20 1140 50

# Lifelines
$lifelines = @(
    @{ Name="Receptionist / Dentist"; X=120 },
    @{ Name="React SPA Client"; X=380 },
    @{ Name="Express API Gateway"; X=640 },
    @{ Name="Conflict Engine"; X=880 },
    @{ Name="MongoDB Store"; X=1080 }
)

foreach ($l in $lifelines) {
    Draw-RoundedRect $g ($l.X - 80) 90 160 36 6 "#0F172A" "#0F172A" 1
    Draw-TextCenter $g $l.Name "Arial" 9.5 $true "#FFFFFF" ($l.X - 80) 90 160 36
    # Vertical Dashed Line
    $pen = New-Object System.Drawing.Pen([System.Drawing.ColorTranslator]::FromHtml("#94A3B8"), 1)
    $pen.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
    $g.DrawLine($pen, [float]$l.X, 126, [float]$l.X, 710)
    $pen.Dispose()
}

# Sequence Steps
# 1. User submits booking
Draw-Arrow $g 120 160 380 160 "#0284C7" 2 "Solid"
Draw-TextCenter $g "1: Select Date, Time Slot, Dentist, Patient" "Arial" 8.5 $true "#0369A1" 120 140 260 20

# 2. Client sends HTTP POST
Draw-Arrow $g 380 205 640 205 "#0284C7" 2 "Solid"
Draw-TextCenter $g "2: POST /api/appointments (Bearer JWT)" "Arial" 8.5 $true "#0369A1" 380 185 260 20

# 3. Gateway verifies JWT & routes
Draw-Arrow $g 640 250 880 250 "#0D9488" 2 "Solid"
Draw-TextCenter $g "3: checkConflict(dentist, date, startTime, endTime)" "Arial" 8.5 $true "#0F766E" 640 230 240 20

# 4. Engine queries DB
Draw-Arrow $g 880 295 1080 295 "#4F46E5" 2 "Solid"
Draw-TextCenter $g "4: find({dentist, date, status: {`$ne: 'cancelled'}})" "Arial" 8.5 $true "#4338CA" 880 275 200 20

# 5. DB returns existing slots
Draw-Arrow $g 1080 340 880 340 "#4F46E5" 2 "Dash"
Draw-TextCenter $g "5: Existing Appointment List" "Arial" 8.5 $false "#4338CA" 880 320 200 20

# Conflict Check Block (Alternative)
Draw-RoundedRect $g 60 380 1080 150 8 "#FEF2F2" "#EF4444" 1
Draw-TextLeft $g "ALTERNATIVE FLOW: TIME OVERLAP CONFLICT DETECTED" "Arial" 9 $true "#B91C1C" 80 390 400 20

Draw-Arrow $g 880 430 640 430 "#EF4444" 2 "Solid"
Draw-TextCenter $g "6a: Conflict Flagged (Slot Occupied)" "Arial" 8.5 $true "#B91C1C" 640 410 240 20

Draw-Arrow $g 640 465 380 465 "#EF4444" 2 "Solid"
Draw-TextCenter $g "7a: HTTP 400 'Dentist is booked for this time slot'" "Arial" 8.5 $true "#B91C1C" 380 445 260 20

Draw-Arrow $g 380 500 120 500 "#EF4444" 2 "Solid"
Draw-TextCenter $g "8a: Display Error Toast & Suggest Adjacent Slots" "Arial" 8.5 $true "#B91C1C" 120 480 260 20

# Happy Path Box
Draw-RoundedRect $g 60 550 1080 150 8 "#F0FDF4" "#16A34A" 1
Draw-TextLeft $g "MAIN SUCCESS FLOW: NO TEMPORAL CONFLICT" "Arial" 9 $true "#15803D" 80 560 400 20

Draw-Arrow $g 880 595 1080 595 "#16A34A" 2 "Solid"
Draw-TextCenter $g "6b: insertOne({ status: 'scheduled' })" "Arial" 8.5 $true "#15803D" 880 575 200 20

Draw-Arrow $g 1080 625 640 625 "#16A34A" 2 "Dash"
Draw-TextCenter $g "7b: Document Saved (ObjectId)" "Arial" 8.5 $false "#15803D" 640 605 440 20

Draw-Arrow $g 640 655 380 655 "#16A34A" 2 "Solid"
Draw-TextCenter $g "8b: HTTP 201 Created + Appointment Payload" "Arial" 8.5 $true "#15803D" 380 635 260 20

Draw-Arrow $g 380 685 120 685 "#16A34A" 2 "Solid"
Draw-TextCenter $g "9b: Slot Rendered in Calendar (Green Card) + Reminder Dispatched" "Arial" 8.5 $true "#15803D" 120 665 260 20

$c.Bitmap.Save("$outputDir\sequence_appointment.png", [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$c.Bitmap.Dispose()

# ==============================================================================
# 7. DIAGRAM: STATE TRANSITION DIAGRAM (APPOINTMENT LIFECYCLE)
# ==============================================================================
Write-Host "Rendering 7. State Transition Diagram (Appointment Lifecycle)..."
$c = New-Canvas 1200 600 "#F8FAFC"
$g = $c.Graphics

# Header
Draw-RoundedRect $g 30 20 1140 50 8 "#0F172A" "#0F172A" 1
Draw-TextCenter $g "DentCare – Finite State Machine: Appointment Lifecycle State Transitions" "Arial" 15 $true "#FFFFFF" 30 20 1140 50

# Initial Circle (Black Filled)
$brush = New-Object System.Drawing.SolidBrush([System.Drawing.ColorTranslator]::FromHtml("#0F172A"))
$g.FillEllipse($brush, 60, 200, 30, 30)
$brush.Dispose()
Draw-Arrow $g 90 215 150 215 "#0F172A" 2 "Solid"
Draw-TextCenter $g "Book Slot" "Arial" 8.5 $true "#0F172A" 80 190 80 20

# State 1: Scheduled
Draw-RoundedRect $g 150 185 180 60 12 "#E0F2FE" "#0284C7" 2
Draw-TextCenter $g "SCHEDULED`n(Initial Booking)" "Arial" 10 $true "#0369A1" 150 185 180 60

# State 2: Confirmed
Draw-RoundedRect $g 450 185 180 60 12 "#FEF3C7" "#D97706" 2
Draw-TextCenter $g "CONFIRMED`n(Patient Verified)" "Arial" 10 $true "#B45309" 450 185 180 60

# Transition Scheduled -> Confirmed
Draw-Arrow $g 330 215 450 215 "#D97706" 2 "Solid"
Draw-TextCenter $g "SMS / Phone Confirmed" "Arial" 8.5 $true "#B45309" 325 190 130 20

# State 3: Completed
Draw-RoundedRect $g 750 185 180 60 12 "#DCFCE7" "#16A34A" 2
Draw-TextCenter $g "COMPLETED`n(Procedure Finished)" "Arial" 10 $true "#15803D" 750 185 180 60

# Transition Confirmed -> Completed
Draw-Arrow $g 630 215 750 215 "#16A34A" 2 "Solid"
Draw-TextCenter $g "Treatment Delivered & Billed" "Arial" 8.5 $true "#15803D" 625 190 130 20

# Final State (Double Circle)
$pen1 = New-Object System.Drawing.Pen([System.Drawing.ColorTranslator]::FromHtml("#0F172A"), 2)
$g.DrawEllipse($pen1, 1030, 195, 40, 40)
$brush = New-Object System.Drawing.SolidBrush([System.Drawing.ColorTranslator]::FromHtml("#0F172A"))
$g.FillEllipse($brush, 1038, 203, 24, 24)
$brush.Dispose()
$pen1.Dispose()

Draw-Arrow $g 930 215 1030 215 "#0F172A" 2 "Solid"
Draw-TextCenter $g "Archived" "Arial" 8.5 $true "#0F172A" 930 190 100 20

# Terminal States (Below): Cancelled & No-Show
# State 4: Cancelled
Draw-RoundedRect $g 300 420 180 60 12 "#FEE2E2" "#DC2626" 2
Draw-TextCenter $g "CANCELLED`n(Prior to Appointment)" "Arial" 10 $true "#B91C1C" 300 420 180 60

# State 5: No-Show
Draw-RoundedRect $g 600 420 180 60 12 "#F3E8FF" "#7C3AED" 2
Draw-TextCenter $g "NO-SHOW`n(Patient Missed Slot)" "Arial" 10 $true "#6D28D9" 600 420 180 60

# Transitions to Cancelled
Draw-Arrow $g 240 245 350 420 "#DC2626" 2 "Solid"
Draw-TextCenter $g "Patient Cancels >= 2h" "Arial" 8 $true "#B91C1C" 180 320 150 20

Draw-Arrow $g 510 245 420 420 "#DC2626" 2 "Solid"

# Transitions to No-Show
Draw-Arrow $g 560 245 660 420 "#7C3AED" 2 "Solid"
Draw-TextCenter $g "Grace Period Expired (> 20 min)" "Arial" 8 $true "#6D28D9" 580 330 170 20

# Cancelled & No-Show to Archive
Draw-Arrow $g 480 450 1045 235 "#475569" 1 "Dash"
Draw-Arrow $g 780 450 1045 235 "#475569" 1 "Dash"

$c.Bitmap.Save("$outputDir\state_transition_appointment.png", [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$c.Bitmap.Dispose()

Write-Host "All 7 diagrams generated successfully in docs\diagrams\ !"
