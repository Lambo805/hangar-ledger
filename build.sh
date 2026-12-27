#!/bin/bash
# Builds HangarLedger-Setup.exe on Linux: Windows Python + the app + a small launcher + an installer.
set -e
cd "$(dirname "$0")"; X=../rt/x; WH=../rt/wh; B=build/Hangar\ Ledger; V=0.1.11
rm -rf build; mkdir -p "$B/runtime/DLLs" "$B/runtime/site"
R="$B/runtime"
cp $X/python.exe $X/pythonw.exe $X/python3.dll $X/python313.dll $X/vcruntime140.dll $X/vcruntime140_1.dll $X/msvcp140.dll "$R/"
for d in _asyncio _bz2 _ctypes _decimal _elementtree _lzma _overlapped _queue _socket _uuid _wmi _zoneinfo _multiprocessing pyexpat select unicodedata winsound; do cp $X/DLLs/$d.pyd "$R/DLLs/"; done
find $X/Library/bin $X -maxdepth 1 \( -iname 'ffi*.dll' -o -iname 'libexpat.dll' -o -iname 'liblzma.dll' -o -iname 'libbz2.dll' -o -iname 'zlib.dll' -o -iname 'libmpdec*.dll' \) -exec cp {} "$R/" \;
python3 - "$X/Lib" "$R/python313.zip" <<'P'
import sys,zipfile,py_compile,os,pathlib,importlib.util,marshal
src,out=pathlib.Path(sys.argv[1]),sys.argv[2]
SKIP={'test','idlelib','tkinter','turtledemo','lib2to3','ensurepip','site-packages','__pycache__','pydoc_data','venv','sqlite3','unittest','turtle.py','__phello__','_pyrepl','msilib'}
assert sys.version_info[:2]==(3,13)
n=0
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(src.rglob('*.py')):
        rel=p.relative_to(src)
        if rel.parts[0] in SKIP or '__pycache__' in rel.parts or 'tests' in rel.parts: continue
        try: code=compile(p.read_bytes(),str(rel),'exec',dont_inherit=True)
        except SyntaxError: continue
        z.writestr(zipfile.ZipInfo(str(rel.with_suffix('.pyc')),(2026,1,1,0,0,0)),importlib.util.MAGIC_NUMBER+b'\0'*12+marshal.dumps(code),zipfile.ZIP_DEFLATED); n+=1
print('stdlib',n)
P
for w in $WH/{grpcio,protobuf,pillow,pystray,six,typing_ext}*.whl; do unzip -qo $w -d "$R/site"; done
rm -rf "$R/site/"{*/tests,PIL/_avif*,PIL/_webp*,PIL/_imagingft*,PIL/_imagingcms*,PIL/_imagingtk*,grpc/_cython/_cygrpc}
printf 'python313.zip\nDLLs\nsite\n' > "$R/python313._pth"
cp -r src "$B/app"; find "$B" -name __pycache__ -prune -exec rm -rf {} +
L="$B/app/licenses"; for p in python libexpat liblzma libzlib libffi libmpdec; do cat ../rt/lic/$p/info/licenses/* > "$L/$p.txt"; done
cp ../rt/lic/vc14_runtime/info/licenses/LICENSE.TXT "$L/Microsoft-VC-runtime.txt"; [ -d ../rt/lic/bzip2/info/licenses ] && cat ../rt/lic/bzip2/info/licenses/* > "$L/bzip2.txt" || true
for d in "$R"/site/*.dist-info; do n=$(basename "$d" .dist-info); find "$d" \( -iname 'LICEN*' -o -iname 'COPYING*' -o -iname NOTICE\* \) -type f -exec cat {} + > "$L/$n.txt"; done
cp icon.ico "$B/icon.ico"
cat > build/launch.rc <<P
1 ICON "icon.ico"
1 VERSIONINFO
FILEVERSION ${V//./,},0
PRODUCTVERSION ${V//./,},0
BEGIN
BLOCK "StringFileInfo" BEGIN BLOCK "040904B0" BEGIN
VALUE "ProductName","Hangar Ledger\0" VALUE "FileDescription","Hangar Ledger\0" VALUE "FileVersion","$V\0" VALUE "ProductVersion","$V\0" VALUE "OriginalFilename","Hangar Ledger.exe\0"
END END
BLOCK "VarFileInfo" BEGIN VALUE "Translation",0x409,0x4B0 END
END
P
x86_64-w64-mingw32-windres -I. build/launch.rc build/launch.o
x86_64-w64-mingw32-gcc -municode -mwindows -Os -s -static launch.c build/launch.o -o "$B/Hangar Ledger.exe"
du -sh "$B"; makensis -V2 -DVERSION=$V installer.nsi; ls -la build/*.exe
