#ifndef UNICODE
#define UNICODE
#endif
#ifndef _UNICODE
#define _UNICODE
#endif
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdlib.h>

#define MAX_LONG_PATH 32768

static const wchar_t* command_tail(const wchar_t* cmd) {
    if (!cmd) return L"";
    while (*cmd == L' ' || *cmd == L'\t') cmd++;
    if (*cmd == L'"') {
        cmd++;
        while (*cmd && *cmd != L'"') cmd++;
        if (*cmd == L'"') cmd++;
    } else {
        while (*cmd && *cmd != L' ' && *cmd != L'\t') cmd++;
    }
    while (*cmd == L' ' || *cmd == L'\t') cmd++;
    return cmd;
}

static void show_error(const wchar_t* text) {
    MessageBoxW(NULL, text, L"AI 会话清理器启动失败", MB_OK | MB_ICONERROR);
}

static int file_exists(const wchar_t* path) {
    DWORD attr = GetFileAttributesW(path);
    return attr != INVALID_FILE_ATTRIBUTES && !(attr & FILE_ATTRIBUTE_DIRECTORY);
}

int WINAPI wWinMain(HINSTANCE hInstance, HINSTANCE hPrevInstance, PWSTR pCmdLine, int nCmdShow) {
    (void)hInstance;
    (void)hPrevInstance;
    (void)pCmdLine;
    (void)nCmdShow;

    wchar_t* exe_dir = (wchar_t*)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, MAX_LONG_PATH * sizeof(wchar_t));
    wchar_t* pythonw = (wchar_t*)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, MAX_LONG_PATH * sizeof(wchar_t));
    wchar_t* script = (wchar_t*)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, MAX_LONG_PATH * sizeof(wchar_t));
    if (!exe_dir || !pythonw || !script) {
        show_error(L"内存不足，无法启动程序。");
        return 1;
    }

    DWORD len = GetModuleFileNameW(NULL, exe_dir, MAX_LONG_PATH);
    if (len == 0 || len >= MAX_LONG_PATH) {
        show_error(L"无法获取程序所在目录路径。");
        return 1;
    }

    wchar_t* slash = NULL;
    for (wchar_t* p = exe_dir; *p; p++) {
        if (*p == L'\\' || *p == L'/') slash = p;
    }
    if (!slash) {
        show_error(L"无法解析程序目录。");
        return 1;
    }
    *slash = L'\0';

    size_t dir_len = (size_t)(slash - exe_dir);
    if (dir_len + 32 >= MAX_LONG_PATH) {
        show_error(L"程序路径过长，请将文件夹移动到较短的路径下重试。");
        return 1;
    }

    lstrcpyW(pythonw, exe_dir);
    lstrcatW(pythonw, L"\\runtime\\pythonw.exe");
    lstrcpyW(script, exe_dir);
    lstrcatW(script, L"\\app\\run.py");

    if (!file_exists(pythonw)) {
        show_error(L"缺少运行环境文件 runtime\\pythonw.exe。\n\n请完整解压便携版文件夹后再运行，不要单独移动 EXE。");
        return 1;
    }
    if (!file_exists(script)) {
        show_error(L"缺少程序文件 app\\run.py。\n\n请完整解压便携版文件夹后再运行。");
        return 1;
    }

    const wchar_t* tail = command_tail(GetCommandLineW());
    size_t tail_len = (size_t)lstrlenW(tail);
    size_t cmd_cap = (size_t)lstrlenW(pythonw) + (size_t)lstrlenW(script) + tail_len + 32;
    wchar_t* cmd_line = (wchar_t*)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, cmd_cap * sizeof(wchar_t));
    if (!cmd_line) {
        show_error(L"内存不足，无法构建启动命令。");
        return 1;
    }

    lstrcpyW(cmd_line, L"\"");
    lstrcatW(cmd_line, pythonw);
    lstrcatW(cmd_line, L"\" -I -s \"");
    lstrcatW(cmd_line, script);
    lstrcatW(cmd_line, L"\"");
    if (tail_len > 0) {
        lstrcatW(cmd_line, L" ");
        lstrcatW(cmd_line, tail);
    }

    HANDLE job = CreateJobObjectW(NULL, NULL);
    if (job) {
        JOBOBJECT_EXTENDED_LIMIT_INFORMATION info;
        ZeroMemory(&info, sizeof(info));
        info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
        SetInformationJobObject(job, JobObjectExtendedLimitInformation, &info, sizeof(info));
    }

    STARTUPINFOW si;
    PROCESS_INFORMATION pi;
    ZeroMemory(&si, sizeof(si));
    ZeroMemory(&pi, sizeof(pi));
    si.cb = sizeof(si);

    if (!CreateProcessW(pythonw, cmd_line, NULL, NULL, FALSE, CREATE_NO_WINDOW, NULL, NULL, &si, &pi)) {
        DWORD err = GetLastError();
        wchar_t msg[512];
        wsprintfW(msg,
                  L"无法启动 Python 运行时（错误码 %lu）。\n\n如果被安全软件拦截，可直接双击同目录下的“免EXE启动.cmd”或“诊断启动.cmd”。",
                  (unsigned long)err);
        show_error(msg);
        if (job) CloseHandle(job);
        return 1;
    }

    if (job) {
        AssignProcessToJobObject(job, pi.hProcess);
    }

    CloseHandle(pi.hThread);
    WaitForSingleObject(pi.hProcess, INFINITE);

    DWORD exit_code = 0;
    if (!GetExitCodeProcess(pi.hProcess, &exit_code)) {
        exit_code = 1;
    }

    CloseHandle(pi.hProcess);
    if (job) CloseHandle(job);
    return (int)exit_code;
}
