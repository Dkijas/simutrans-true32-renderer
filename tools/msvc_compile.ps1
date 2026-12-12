# msvc_compile.ps1 -Tree <src tree> -Name <label> -Depth <16|0> [-Std <c++14|c++17|default>]
# LAB: MSVC 14.44 (VS 2022 Community) COMPILE-ONLY check of the translation units touched by r12424 and stage 2, with the
# defines of Simutrans-GDI.vcxproj / Simutrans-Server.vcxproj (Release). No link: third-party libraries are not installed for MSVC.
# SDL headers are copied from MSYS2 into a private include root so that no MinGW C/C++ header can shadow MSVC's own.
# Output: logs/msvc-<Name>.log (all compiler output) and one summary line on stdout.
param([string]$Tree, [string]$Name, [string]$Depth = "16", [string]$Std = "default", [string]$Set = "standard")
$L = "$LAB/_stlab-xr32-feedback-01"
$vc = "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat"
$inc = "$L\work\msvc-inc"
if (-not (Test-Path "$inc\SDL3")) {
    New-Item -ItemType Directory -Force $inc | Out-Null
    Copy-Item -Recurse "C:\msys64\mingw64\include\SDL3" "$inc\SDL3"
    Copy-Item -Recurse "C:\msys64\mingw64\include\SDL2" "$inc\SDL2"
    # zconf.h: the MinGW configure value "#if 1" for Z_HAVE_UNISTD_H (line 446) is set to 0 by hand after the copy (MSVC has no unistd.h)
    foreach ($h in @("zlib.h","zconf.h","bzlib.h","zstd.h","pthread.h","pthread_compat.h","pthread_unistd.h","pthread_time.h","pthread_signal.h","sched.h")) { if (Test-Path "C:\msys64\mingw64\include\$h") { Copy-Item "C:\msys64\mingw64\include\$h" "$inc\$h" } }
    $z = Get-Content "$inc\zconf.h"; $z[445] = "#if 0     /* LAB: MSVC compile check, MinGW configure value disabled */"; $z | Set-Content -Encoding ascii "$inc\zconf.h"
}
$obj = "$L\work\msvc-obj\$Name"
if (Test-Path $obj) { Remove-Item -Recurse -Force $obj }
New-Item -ItemType Directory -Force $obj | Out-Null
$src = "$Tree\src\simutrans"
$tus = @("display\simgraph0.cc", "display\simgraph16.cc", "descriptor\ground_desc.cc", "descriptor\reader\image_reader.cc",
         "simmesg.cc", "dataobj\gameinfo.cc", "dataobj\tabfile.cc", "sys\simsys_w.cc", "sys\simsys_s3.cc")
# -Set xr32 (depth 32): the XR32 renderer and loader units plus the colour boundaries; the XR32 image unit has either name
if ($Set -eq "xr32") {
    $img = "display\xr32_image.cc"; if (-not (Test-Path "$src\$img")) { $img = "display\stlab_xr32.cc" }
    $tus = @("display\simgraph32.cc", $img, "dataobj\pakset_manager.cc", "descriptor\ground_desc.cc", "descriptor\reader\image_reader.cc",
             "simmesg.cc", "dataobj\gameinfo.cc", "dataobj\tabfile.cc", "sys\simsys_w.cc", "sys\simsys_s3.cc")
}
$defs = "/DUSE_ZSTD /DCOLOUR_DEPTH=$Depth /DMULTI_THREAD=1 /DMSG_LEVEL=3 /DNDEBUG /DNOMINMAX /DWIN32_LEAN_AND_MEAN /DWINVER=_WIN32_WINNT_WIN8 /DREVISION=12425"
$stdopt = ""
if ($Std -ne "default") { $stdopt = "/std:$Std" }
$log = "$L\logs\msvc-$Name.log"
$lines = @()
$ok = 0; $fail = 0
foreach ($tu in $tus) {
    if ($Depth -eq "0" -and $tu -like "*simgraph16*") { continue }   # not part of the depth-0 (server) build
    $extra = "/I`"$inc`""
    if ($tu -like "*simsys_s3*") { $extra = "/DSDL_MAIN_HANDLED /I`"$inc`"" }
    if ($tu -like "*simsys_s2*") { $extra = "/I`"$inc`" /I`"$inc\SDL2`"" }
    $cmd = "`"$vc`" >nul 2>&1 && cl /nologo /c /EHsc /W3 /O2 $stdopt $defs $extra /I`"$src`" /Fo`"$obj\\`" `"$src\$tu`""
    $out = cmd /c $cmd 2>&1
    $rc = $LASTEXITCODE
    if ($rc -eq 0) { $ok++ } else { $fail++ }
    $lines += "=== $tu rc=$rc"
    $lines += $out
}
$lines | Out-File -Encoding utf8 $log
$warn = ($lines | Select-String -Pattern ": warning C" ).Count
$err = ($lines | Select-String -Pattern ": error C|fatal error" ).Count
"msvc $Name set=$Set depth=$Depth std=$Std : $ok compiled, $fail failed, $warn warning lines, $err error lines (log $log)"
