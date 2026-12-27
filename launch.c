/* Starts the app with the Python that comes with it. No console window. */
#include <windows.h>
#include <wchar.h>
int WINAPI wWinMain(HINSTANCE h, HINSTANCE p, PWSTR args, int show) {
    static wchar_t dir[4096], cmd[16384];
    DWORD n = GetModuleFileNameW(NULL, dir, 4000);
    if (!n || n >= 4000) return 1;
    *wcsrchr(dir, L'\\') = 0;
    _snwprintf(cmd, 16383, L"\"%ls\\runtime\\pythonw.exe\" \"%ls\\app\\main.py\" %ls", dir, dir, args ? args : L"");
    STARTUPINFOW si = {sizeof si}; PROCESS_INFORMATION pi;
    if (!CreateProcessW(NULL, cmd, NULL, NULL, FALSE, 0, NULL, dir, &si, &pi)) {
        MessageBoxW(NULL, L"Some of Hangar Ledger's files are missing. Please install it again.", L"Hangar Ledger", MB_ICONERROR);
        return 1;
    }
    AllowSetForegroundWindow(pi.dwProcessId);
    CloseHandle(pi.hThread); CloseHandle(pi.hProcess);
    return 0;
}
