Get-CimInstance Win32_OperatingSystem | Select-Object Caption, OSArchitecture, @{n='FreeRAM_GB';e={[math]::Round($_.FreePhysicalMemory/1MB,1)}}
Get-CimInstance Win32_Processor | Select-Object Name
Get-CimInstance Win32_ComputerSystem | Select-Object @{n='RAM_GB';e={[math]::Round($_.TotalPhysicalMemory/1GB,1)}}
Get-CimInstance Win32_VideoController | Select-Object Name, DriverVersion
Get-PSDrive C | Select-Object @{n='FreeDisk_GB';e={[math]::Round($_.Free/1GB,1)}}
py -0p
git --version
node --version
nvidia-smi
