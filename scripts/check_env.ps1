Get-CimInstance Win32_OperatingSystem | Format-List Caption, Version, OSArchitecture
Get-CimInstance Win32_Processor | Format-List Name, NumberOfCores
"RAM GB: {0:N1}" -f ((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
Get-CimInstance Win32_VideoController | Format-List Name, DriverVersion
Get-PSDrive -PSProvider FileSystem | Format-Table Name, Free, Used
foreach ($t in "py", "python", "rustc", "cargo", "node", "git", "nvidia-smi") {
    if (Get-Command $t -ErrorAction SilentlyContinue) {
        "--- $t"
        if ($t -eq "py") { py -0 } elseif ($t -eq "nvidia-smi") { nvidia-smi } else { & $t --version }
    } else { "--- $t : NOT FOUND" }
}
