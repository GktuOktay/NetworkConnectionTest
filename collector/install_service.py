import os
import sys
import platform
import subprocess
import shutil

# Paths
COLLECTOR_DIR = os.path.dirname(os.path.abspath(__file__))
COLLECTOR_SCRIPT = os.path.join(COLLECTOR_DIR, "collector.py")
PYTHON_EXE = sys.executable

def install_mac():
    print("Installing macOS service (launchd)...")
    plist_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.internet.monitoring.collector</string>
    <key>ProgramArguments</key>
    <array>
        <string>{PYTHON_EXE}</string>
        <string>{COLLECTOR_SCRIPT}</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>WorkingDirectory</key>
    <string>{COLLECTOR_DIR}</string>
    <key>StandardOutPath</key>
    <string>{os.path.join(COLLECTOR_DIR, "collector.log")}</string>
    <key>StandardErrorPath</key>
    <string>{os.path.join(COLLECTOR_DIR, "collector_error.log")}</string>
</dict>
</plist>
"""
    home = os.path.expanduser("~")
    plist_dir = os.path.join(home, "Library", "LaunchAgents")
    os.makedirs(plist_dir, exist_ok=True)
    plist_path = os.path.join(plist_dir, "com.internet.monitoring.collector.plist")
    
    with open(plist_path, "w") as f:
        f.write(plist_content)
        
    print(f"Plist written to {plist_path}")
    
    # Load the agent
    try:
        subprocess.run(["launchctl", "unload", plist_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        res = subprocess.run(["launchctl", "load", plist_path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if res.returncode == 0:
            print("Successfully loaded launchd agent. Collector is now running in the background!")
        else:
            print(f"Failed to load launchd agent: {res.stderr}")
    except Exception as e:
        print(f"Error loading launchd: {e}")

def install_windows():
    print("Installing Windows service using NSSM...")
    nssm_url = "https://nssm.cc/release/nssm-2.24.zip"
    print("To install as a Windows Service:")
    print("1. Download NSSM from: " + nssm_url)
    print("2. Run the following command in Administrator Command Prompt:")
    print(f'   nssm install InternetCollectorService "{PYTHON_EXE}" "{COLLECTOR_SCRIPT}"')
    print('3. Set the startup directory to the collector directory.')
    print('4. Start the service: nssm start InternetCollectorService')
    
    # Generate helper batch file
    bat_path = os.path.join(COLLECTOR_DIR, "register_win_service.bat")
    with open(bat_path, "w") as f:
        f.write(f'@echo off\n')
        f.write(f'echo Installing Windows Service...\n')
        f.write(f'echo Please ensure nssm.exe is in your system PATH or in this folder.\n')
        f.write(f'nssm install InternetCollectorService "{PYTHON_EXE}" "{COLLECTOR_SCRIPT}"\n')
        f.write(f'nssm set InternetCollectorService AppDirectory "{COLLECTOR_DIR}"\n')
        f.write(f'nssm start InternetCollectorService\n')
        f.write(f'pause\n')
    print(f"Helper batch script written to {bat_path}")

def install_linux():
    print("Installing Linux service (systemd)...")
    service_content = f"""[Unit]
Description=Internet Connection Monitoring Data Collector
After=network.target

[Service]
Type=simple
User={os.getlogin() if hasattr(os, "getlogin") else "root"}
WorkingDirectory={COLLECTOR_DIR}
ExecStart={PYTHON_EXE} {COLLECTOR_SCRIPT}
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
"""
    service_path = "/etc/systemd/system/internet-collector.service"
    print(f"Writing systemd service file. sudo permission may be requested...")
    
    temp_path = os.path.join(COLLECTOR_DIR, "internet-collector.service")
    with open(temp_path, "w") as f:
        f.write(service_content)
        
    print(f"Copying service file to {service_path}...")
    try:
        subprocess.run(["sudo", "cp", temp_path, service_path], check=True)
        subprocess.run(["sudo", "systemctl", "daemon-reload"], check=True)
        subprocess.run(["sudo", "systemctl", "enable", "internet-collector"], check=True)
        subprocess.run(["sudo", "systemctl", "start", "internet-collector"], check=True)
        print("Systemd service installed and started successfully!")
    except Exception as e:
        print(f"Failed to install systemd service: {e}")
        print("Please copy the following content manually to /etc/systemd/system/internet-collector.service:")
        print(service_content)

def main():
    system = platform.system().lower()
    if system == "darwin":
        install_mac()
    elif system == "windows":
        install_windows()
    elif system == "linux":
        install_linux()
    else:
        print(f"Unsupported operating system: {system}")

if __name__ == "__main__":
    main()
