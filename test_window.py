"""Opens, reopens, minimises, restarts and quits the packaged app with its own data folder, counting windows each time."""
import os,sys,subprocess,time,ctypes,pathlib,json
root=pathlib.Path(sys.argv[1]);data=pathlib.Path(sys.argv[2]);sys.path.insert(0,str(root/'app'));import main
env={**os.environ,'HANGAR_LEDGER_DATA':str(data)};exe=str(root/'Hangar Ledger.exe');prof=data/'window'
W=lambda:main.our_windows(prof)
def until(f,s=12):
    t=time.time()
    while time.time()-t<s:
        if f():return True
        time.sleep(.2)
    return False
stop=lambda:subprocess.run([str(root/'runtime/python.exe'),str(root/'app/main.py'),'--stop'],env=env)
subprocess.run([exe],env=env);print('opens:',until(lambda:len(W())==1),len(W()))
subprocess.run([exe],env=env);time.sleep(3);print('open again, windows:',len(W()))
ctypes.windll.user32.ShowWindow(ctypes.c_void_p(W()[0]),6);subprocess.run([exe],env=env);time.sleep(2);print('minimised then opened, windows:',len(W()),'minimised:',bool(ctypes.windll.user32.IsIconic(ctypes.c_void_p(W()[0]))))
stop();print('quit closes window:',until(lambda:not W(),5))
# leftover window from a version that didn't close it: end only the program this test started, keep its window
subprocess.run([exe],env=env);until(lambda:len(W())==1);old=W()
r=subprocess.run(['powershell','-NoProfile','-Command',"Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | ? { $_.CommandLine -like '*"+root.name+"\\app\\main.py*' } | % { Stop-Process -Id $_.ProcessId -Force; $_.ProcessId }"],capture_output=True,text=True);print('ended test copy',r.stdout.strip(),'leftover windows',len(W()))
subprocess.run([exe],env=env);until(lambda:W() and W()!=old);time.sleep(2);print('after restart, windows:',len(W()),'new one:',W()!=old)
stop();print('all closed:',until(lambda:not W(),5))
