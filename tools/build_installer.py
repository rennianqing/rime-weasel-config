import os
import shutil
import subprocess

STAGING_DIR = r"D:\Program Files\Rime\installer_staging"
DIST_DIR = r"D:\Program Files\Rime\dist"
USER_SRC = r"D:\Program Files\Rime\user"
WEASEL_SRC = r"D:\Program Files\Rime\weasel-0.17.4"

os.makedirs(STAGING_DIR, exist_ok=True)
os.makedirs(DIST_DIR, exist_ok=True)

# 0. Stage fonts
fonts_dir = os.path.join(STAGING_DIR, 'fonts')
os.makedirs(fonts_dir, exist_ok=True)
font_src = r'C:\Windows\Fonts'
for f in ['HarmonyOS_Sans_SC_Regular.ttf', 'HarmonyOS_Sans_SC_Bold.ttf', 'HarmonyOS_Sans_SC_Medium.ttf']:
    shutil.copy2(os.path.join(font_src, f), os.path.join(fonts_dir, f))

# 1. Stage weasel binaries
weasel_dst = os.path.join(STAGING_DIR, "weasel-0.17.4")
if os.path.exists(weasel_dst):
    shutil.rmtree(weasel_dst)

print("Staging weasel binaries...")
shutil.copytree(WEASEL_SRC, weasel_dst, ignore=shutil.ignore_patterns("uninstall.exe", "*.log"))

# 2. Stage user configuration & prebuilt tables
user_dst = os.path.join(STAGING_DIR, "user")
if os.path.exists(user_dst):
    shutil.rmtree(user_dst)

print("Staging user configuration and pre-built binaries...")
shutil.copytree(
    USER_SRC,
    user_dst,
    ignore=shutil.ignore_patterns(
        ".git",
        "*.userdb",
        "installation.yaml",
        "user.yaml",
        "*.log",
        "build_temp",
        "cn_dicts",
        "tools",
    )
)

# Reset pinned_candidates.txt in staging to a clean template (do not ship personal pins)
with open(os.path.join(user_dst, "pinned_candidates.txt"), "w", encoding="utf-8") as f:
    f.write("# 快捷键置顶候选词列表 (Ctrl+↑ 置顶, Ctrl+↓ 取消置顶)\n")
    f.write("# 格式：编码<Tab>字词（支持手动编辑，编辑后重新部署即可生效）\n")

# Verify grammar model is present in staging
gram_staged = os.path.join(user_dst, "wanxiang-lts-zh-hans.gram")
assert os.path.exists(gram_staged), f"Grammar model not found at {gram_staged}"
print(f"Verified grammar model staged: {gram_staged} ({os.path.getsize(gram_staged):,} bytes)")

# 3. Create Inno Setup script
iss_path = os.path.join(STAGING_DIR, "setup.iss")
iss_content = r''' ; Inno Setup Script for Rime Weasel Custom Package
; Generated for rennianqing/rime-weasel-config

#define MyAppName "小狼毫输入法"
#define MyAppVersion "1.3.0"
#define MyAppPublisher "rennianqing"
#define MyAppURL "https://github.com/rennianqing/rime-weasel-config"
#define MyAppExeName "WeaselServer.exe"

[Setup]
AppId={{5A8D293E-0518-4712-B2A4-F2D7103CE8B9}
AppName={#MyAppName} (Rime Weasel) 定制增强版
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName=D:\Program Files\Rime
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=D:\Program Files\Rime\dist
OutputBaseFilename=Weasel-Setup-v1.3.0-Enhanced
Compression=lzma2/normal
SolidCompression=yes
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64
WizardStyle=modern
DisableDirPage=no
DirExistsWarning=no
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[Files]
; 1. 自动安装并注册鸿蒙黑体（全系列无依赖支持）
Source: "fonts\HarmonyOS_Sans_SC_Regular.ttf"; DestDir: "{autofonts}"; FontInstall: "HarmonyOS Sans SC"; Flags: onlyifdoesntexist uninsneveruninstall
Source: "fonts\HarmonyOS_Sans_SC_Bold.ttf"; DestDir: "{autofonts}"; FontInstall: "HarmonyOS Sans SC Bold"; Flags: onlyifdoesntexist uninsneveruninstall
Source: "fonts\HarmonyOS_Sans_SC_Medium.ttf"; DestDir: "{autofonts}"; FontInstall: "HarmonyOS Sans SC Medium"; Flags: onlyifdoesntexist uninsneveruninstall

; 2. 小狼毫引擎核心程序
Source: "weasel-0.17.4\*"; DestDir: "{app}\weasel-0.17.4"; Flags: ignoreversion recursesubdirs createallsubdirs

; 3. 定制用户配置、字典及预编译二进制缓存（零等待秒开）
Source: "user\*"; DestDir: "{app}\user"; Flags: ignoreversion recursesubdirs createallsubdirs

[Registry]
; HKLM 注册表路径配置
Root: HKLM; Subkey: "Software\Rime\Weasel"; ValueType: string; ValueName: "WeaselServerRoot"; ValueData: "{app}\weasel-0.17.4"; Flags: uninsdeletevalue
Root: HKLM; Subkey: "Software\Rime\Weasel"; ValueType: string; ValueName: "RimeUserDir"; ValueData: "{app}\user"; Flags: uninsdeletevalue

; HKCU 注册表路径配置
Root: HKCU; Subkey: "Software\Rime\Weasel"; ValueType: string; ValueName: "WeaselServerRoot"; ValueData: "{app}\weasel-0.17.4"; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Rime\Weasel"; ValueType: string; ValueName: "RimeUserDir"; ValueData: "{app}\user"; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Rime\Weasel"; ValueType: string; ValueName: "ToggleImeOnOpenClose"; ValueData: "no"; Flags: uninsdeletevalue

; 彻底注销 Windows 00000010 与 00000070 系统热键强占（保证 Ctrl+Space 极速即刻响应，彻底消除释放时序依赖）
Root: HKCU; Subkey: "Control Panel\Input Method\Hot Keys\00000010"; ValueType: binary; ValueName: "Key Modifiers"; ValueData: "00 c0 00 00"; Flags: uninsdeletekeyifempty
Root: HKCU; Subkey: "Control Panel\Input Method\Hot Keys\00000010"; ValueType: binary; ValueName: "Virtual Key"; ValueData: "ff 00 00 00"; Flags: uninsdeletekeyifempty
Root: HKCU; Subkey: "Control Panel\Input Method\Hot Keys\00000010"; ValueType: binary; ValueName: "Target IME"; ValueData: "00 00 00 00"; Flags: uninsdeletekeyifempty

Root: HKCU; Subkey: "Control Panel\Input Method\Hot Keys\00000070"; ValueType: binary; ValueName: "Key Modifiers"; ValueData: "00 c0 00 00"; Flags: uninsdeletekeyifempty
Root: HKCU; Subkey: "Control Panel\Input Method\Hot Keys\00000070"; ValueType: binary; ValueName: "Virtual Key"; ValueData: "ff 00 00 00"; Flags: uninsdeletekeyifempty
Root: HKCU; Subkey: "Control Panel\Input Method\Hot Keys\00000070"; ValueType: binary; ValueName: "Target IME"; ValueData: "00 00 00 00"; Flags: uninsdeletekeyifempty

[Icons]
Name: "{group}\小狼毫输入法设定"; Filename: "{app}\weasel-0.17.4\WeaselDeployer.exe"; WorkingDir: "{app}\weasel-0.17.4"
Name: "{group}\重新部署"; Filename: "{app}\weasel-0.17.4\WeaselDeployer.exe"; Parameters: "/deploy"; WorkingDir: "{app}\weasel-0.17.4"
Name: "{group}\用户文件夹"; Filename: "{app}\user"
Name: "{group}\卸载小狼毫输入法"; Filename: "{uninstallexe}"

[Code]
// 安装前静默结束可能正在运行的 Weasel 进程，避免文件占用
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ResultCode: Integer;
begin
  Exec('taskkill.exe', '/F /IM WeaselServer.exe /IM WeaselDeployer.exe /T', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Result := '';
end;

[Run]
; 向 Windows 注册小狼毫 TSF 输入法服务（32位+64位）
Filename: "{app}\weasel-0.17.4\WeaselSetup.exe"; Parameters: "/i"; StatusMsg: "正在向 Windows 注册输入法服务..."; Flags: runhidden

; 启动小狼毫常驻服务，实现装完立即可打字
Filename: "{app}\weasel-0.17.4\WeaselServer.exe"; Parameters: "/run"; Description: "立即启动小狼毫输入法服务"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; 卸载前结束服务并注销输入法
Filename: "taskkill.exe"; Parameters: "/F /IM WeaselServer.exe /IM WeaselDeployer.exe /T"; Flags: runhidden; RunOnceId: "KillWeasel"
Filename: "{app}\weasel-0.17.4\WeaselSetup.exe"; Parameters: "/u"; StatusMsg: "正在从 Windows 注销输入法服务..."; Flags: runhidden
'''

with open(iss_path, "w", encoding="utf-8-sig") as f:
    f.write(iss_content)

print("Created setup.iss successfully at:", iss_path)

# 4. Compile with Inno Setup Compiler
iscc_exe = os.path.expandvars(r"%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe")
assert os.path.exists(iscc_exe), f"ISCC.exe not found at {iscc_exe}"

print("Compiling installer with Inno Setup...")
res = subprocess.run([iscc_exe, "/Qp", iss_path], check=True)
print("Build finished! Returncode:", res.returncode)

output_exe = os.path.join(DIST_DIR, "Weasel-Setup-v1.3.0-Enhanced.exe")
if os.path.exists(output_exe):
    print("Generated Setup Installer:", output_exe)
    print("Installer Size:", os.path.getsize(output_exe), "bytes")
else:
    print("Warning: output exe not found at expected path:", output_exe)
