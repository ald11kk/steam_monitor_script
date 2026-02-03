import psutil
import time
import winreg
import os
import re
from datetime import datetime

class SteamMonitor:
    def __init__(self):
        self.steam_path = self.get_steam_path()
        self.monitoring = True
        self.app_names = {}
        self.load_app_names()
        
    def get_steam_path(self):
        try:
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                                r"SOFTWARE\WOW6432Node\Valve\Steam")
            steam_path = winreg.QueryValueEx(key, "InstallPath")[0]
            winreg.CloseKey(key)
            return steam_path
        except:
            return "C:\\Program Files (x86)\\Steam"
    
    def load_app_names(self):
        try:
            steamapps_path = os.path.join(self.steam_path, "steamapps")
            
            if os.path.exists(steamapps_path):
                for filename in os.listdir(steamapps_path):
                    if filename.startswith("appmanifest_") and filename.endswith(".acf"):
                        app_id = filename.replace("appmanifest_", "").replace(".acf", "")
                        manifest_path = os.path.join(steamapps_path, filename)
                        
                        try:
                            with open(manifest_path, 'r', encoding='utf-8', errors='ignore') as f:
                                content = f.read()
                                name_match = re.search(r'"name"\s+"([^"]+)"', content)
                                if name_match:
                                    self.app_names[app_id] = name_match.group(1)
                        except:
                            pass
            
        except:
            pass
    
    def get_app_name(self, app_id):
        app_id = str(app_id).strip()
        
        if app_id in self.app_names:
            return self.app_names[app_id]
        
        try:
            steamapps_path = os.path.join(self.steam_path, "steamapps")
            manifest_file = os.path.join(steamapps_path, f"appmanifest_{app_id}.acf")
            
            if os.path.exists(manifest_file):
                with open(manifest_file, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    name_match = re.search(r'"name"\s+"([^"]+)"', content)
                    if name_match:
                        name = name_match.group(1)
                        self.app_names[app_id] = name
                        return name
        except:
            pass
        
        try:
            libraryfolders_path = os.path.join(self.steam_path, "steamapps", "libraryfolders.vdf")
            if os.path.exists(libraryfolders_path):
                with open(libraryfolders_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    # Ищем дополнительные пути библиотек
                    paths = re.findall(r'"path"\s+"([^"]+)"', content)
                    
                    for lib_path in paths:
                        lib_path = lib_path.replace("\\\\", "\\")
                        manifest_file = os.path.join(lib_path, "steamapps", f"appmanifest_{app_id}.acf")
                        
                        if os.path.exists(manifest_file):
                            with open(manifest_file, 'r', encoding='utf-8', errors='ignore') as f:
                                content = f.read()
                                name_match = re.search(r'"name"\s+"([^"]+)"', content)
                                if name_match:
                                    name = name_match.group(1)
                                    self.app_names[app_id] = name
                                    return name
        except:
            pass
        
        return f"AppID {app_id}"
    
    def get_download_speed(self):
        net_io_start = psutil.net_io_counters()
        time.sleep(1)
        net_io_end = psutil.net_io_counters()
        
        download_speed = net_io_end.bytes_recv - net_io_start.bytes_recv
        download_speed_mb = download_speed / (1024 * 1024)
        
        return download_speed_mb
    
    def is_steam_running(self):
        for proc in psutil.process_iter(['name']):
            try:
                if proc.info['name'].lower() == 'steam.exe':
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return False
    
    def get_downloading_game(self):
        log_path = os.path.join(self.steam_path, "logs", "content_log.txt")
        
        try:
            if os.path.exists(log_path):
                with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = f.readlines()
                    
                    for line in reversed(lines[-300:]):
                        if "AppID" in line:
                            match = re.search(r'AppID\s+(\d+)', line)
                            if match:
                                app_id = match.group(1)
                                game_name = self.get_app_name(app_id)
                                return game_name
        except:
            pass
        
        return "Нет активных загрузок"
    
    def monitor(self):
        print("Мониторинг загрузок Steam")
        print(f"\nПуть Steam: {self.steam_path}")
        print("Проверка каждую минуту. Для остановки: Ctrl+C\n")
        print("─" * 55)
        
        try:
            while self.monitoring:
                if self.is_steam_running():
                    speed = self.get_download_speed()
                    game = self.get_downloading_game()
                    
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    
                    if speed < 0.1:
                        status = "На паузе"
                        speed_str = "0.00 МБ/с"
                    else:
                        status = "Загрузка"
                        speed_str = f"{speed:.2f} МБ/с"
                    
                    print(f"[{timestamp}] {status} | {speed_str:>12} | {game}")
                    
                    with open("steam_monitor.log", "a", encoding='utf-8') as f:
                        f.write(f"[{timestamp}] {status} | {speed_str} | {game}\n")
                else:
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    print(f"[{timestamp}]Steam не запущен")
                
                time.sleep(60)
                
        except KeyboardInterrupt:
            print("\n" + "─" * 55)
            print("Мониторинг остановлен")
            self.monitoring = False

if __name__ == "__main__":
    monitor = SteamMonitor()
    monitor.monitor()