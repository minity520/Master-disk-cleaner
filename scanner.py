"""
C盘清理工具 - 扫描模块
扫描各垃圾文件分类，返回文件列表和总大小
"""

import os
import glob
import ctypes
import shutil
from pathlib import Path


def is_admin():
    """检查是否以管理员权限运行"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except:
        return False


def format_size(size_bytes):
    """格式化文件大小为可读字符串"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def get_size(path):
    """安全获取文件或文件夹大小"""
    total = 0
    try:
        if os.path.isfile(path):
            try:
                return os.path.getsize(path)
            except:
                return 0
        elif os.path.isdir(path):
            for dirpath, dirnames, filenames in os.walk(path, topdown=True):
                # 跳过无法访问的目录
                dirnames[:] = [d for d in dirnames if not d.startswith('$')]
                for f in filenames:
                    try:
                        fp = os.path.join(dirpath, f)
                        if os.path.exists(fp):
                            total += os.path.getsize(fp)
                    except:
                        pass
    except PermissionError:
        pass
    except Exception:
        pass
    return total


def scan_temp_user():
    """扫描用户临时文件夹 (%TEMP%)"""
    temp_path = os.environ.get('TEMP', '')
    if not temp_path or not os.path.exists(temp_path):
        return [], 0

    files = []
    total = 0
    for item in os.listdir(temp_path):
        try:
            item_path = os.path.join(temp_path, item)
            size = get_size(item_path)
            if size > 0:
                files.append((item_path, size, os.path.isfile(item_path)))
                total += size
        except:
            pass
    return files, total


def scan_windows_temp():
    """扫描 Windows 临时文件夹 (C:\\Windows\\Temp)"""
    win_temp = r'C:\Windows\Temp'
    if not os.path.exists(win_temp):
        return [], 0

    files = []
    total = 0
    for item in os.listdir(win_temp):
        try:
            item_path = os.path.join(win_temp, item)
            size = get_size(item_path)
            if size > 0:
                files.append((item_path, size, os.path.isfile(item_path)))
                total += size
        except:
            pass
    return files, total


def scan_prefetch():
    """扫描 Windows 预读取文件 (C:\\Windows\\Prefetch)"""
    prefetch = r'C:\Windows\Prefetch'
    if not os.path.exists(prefetch):
        return [], 0

    files = []
    total = 0
    for item in os.listdir(prefetch):
        try:
            item_path = os.path.join(prefetch, item)
            if os.path.isfile(item_path):
                size = os.path.getsize(item_path)
                files.append((item_path, size, True))
                total += size
        except:
            pass
    return files, total


def scan_thumbcache():
    """扫描缩略图缓存"""
    # 当前用户的缩略图缓存
    user_profile = os.environ.get('USERPROFILE', '')
    thumb_paths = [
        os.path.join(user_profile, 'AppData', 'Local', 'Microsoft', 'Windows', 'Explorer'),
    ]

    files = []
    total = 0
    for thumb_path in thumb_paths:
        if not os.path.exists(thumb_path):
            continue
        try:
            for item in os.listdir(thumb_path):
                if item.lower().startswith('thumbcache') or item.lower() in ('iconcache.db',):
                    item_path = os.path.join(thumb_path, item)
                    if os.path.isfile(item_path):
                        size = os.path.getsize(item_path)
                        files.append((item_path, size, True))
                        total += size
        except:
            pass
    return files, total


def scan_browser_cache():
    """扫描浏览器缓存 (Chrome, Edge)"""
    user_profile = os.environ.get('USERPROFILE', '')
    cache_dirs = []

    # Chrome
    chrome_cache = os.path.join(user_profile, 'AppData', 'Local', 'Google', 'Chrome', 'User Data', 'Default', 'Cache')
    if os.path.exists(chrome_cache):
        cache_dirs.append(('Chrome 缓存', chrome_cache))
    chrome_code_cache = os.path.join(user_profile, 'AppData', 'Local', 'Google', 'Chrome', 'User Data', 'Default', 'Code Cache')
    if os.path.exists(chrome_code_cache):
        cache_dirs.append(('Chrome Code Cache', chrome_code_cache))

    # Edge
    edge_cache = os.path.join(user_profile, 'AppData', 'Local', 'Microsoft', 'Edge', 'User Data', 'Default', 'Cache')
    if os.path.exists(edge_cache):
        cache_dirs.append(('Edge 缓存', edge_cache))
    edge_code_cache = os.path.join(user_profile, 'AppData', 'Local', 'Microsoft', 'Edge', 'User Data', 'Default', 'Code Cache')
    if os.path.exists(edge_code_cache):
        cache_dirs.append(('Edge Code Cache', edge_code_cache))

    # Edge (old style)
    edge_old_cache = os.path.join(user_profile, 'AppData', 'Local', 'Microsoft', 'Edge', 'Cache')
    if os.path.exists(edge_old_cache):
        cache_dirs.append(('Edge 旧缓存', edge_old_cache))

    files = []
    total = 0
    for name, cache_dir in cache_dirs:
        size = get_size(cache_dir)
        if size > 0:
            files.append((cache_dir, size, False, name))
            total += size
    return files, total


def scan_recycle_bin():
    """获取回收站大小（仅统计，不能直接遍历）"""
    # 使用 ctypes 获取回收站信息
    # 实际上回收站清空需要 API 调用，这里返回占位
    # 通过遍历 C:\\$Recycle.Bin 获取
    recycle_path = r'C:\$Recycle.Bin'
    if not os.path.exists(recycle_path):
        return [], 0

    files = []
    total = 0
    try:
        for user_sid in os.listdir(recycle_path):
            user_path = os.path.join(recycle_path, user_sid)
            if os.path.isdir(user_path):
                for item in os.listdir(user_path):
                    try:
                        item_path = os.path.join(user_path, item)
                        size = get_size(item_path)
                        if size > 0:
                            files.append((item_path, size, os.path.isfile(item_path)))
                            total += size
                    except:
                        pass
    except:
        pass
    return files, total


def scan_update_cache():
    """扫描 Windows 更新缓存 (SoftwareDistribution)"""
    sd_path = r'C:\Windows\SoftwareDistribution\Download'
    if not os.path.exists(sd_path):
        return [], 0

    files = []
    total = 0
    try:
        for item in os.listdir(sd_path):
            item_path = os.path.join(sd_path, item)
            size = get_size(item_path)
            if size > 0:
                files.append((item_path, size, os.path.isfile(item_path)))
                total += size
    except:
        pass
    return files, total


def scan_delivery_opt():
    """扫描 Delivery Optimization 文件"""
    do_path = r'C:\Windows\ServiceProfiles\NetworkService\AppData\Local\Microsoft\Windows\DeliveryOptimization\Cache'
    if not os.path.exists(do_path):
        return [], 0

    size = get_size(do_path)
    if size > 0:
        return [(do_path, size, False)], size
    return [], 0


def scan_log_files():
    """扫描系统中的 .log 文件（安全位置）"""
    log_paths = [
        r'C:\Windows\Logs',
        os.path.join(os.environ.get('USERPROFILE', ''), 'AppData', 'Local', 'Temp'),
    ]

    files = []
    total = 0
    for log_path in log_paths:
        if not os.path.exists(log_path):
            continue
        try:
            for dirpath, dirnames, filenames in os.walk(log_path):
                for f in filenames:
                    if f.lower().endswith('.log'):
                        try:
                            fp = os.path.join(dirpath, f)
                            size = os.path.getsize(fp)
                            if size > 0:
                                files.append((fp, size, True))
                                total += size
                        except:
                            pass
        except:
            pass
    return files, total


def scan_tmp_files():
    """扫描系统中的临时 .tmp 文件（安全位置）"""
    tmp_paths = [
        os.path.join(os.environ.get('USERPROFILE', ''), 'AppData', 'Local', 'Temp'),
        r'C:\Windows\Temp',
    ]

    files = []
    total = 0
    for tmp_path in tmp_paths:
        if not os.path.exists(tmp_path):
            continue
        try:
            for item in os.listdir(tmp_path):
                if item.lower().endswith('.tmp') or item.lower().endswith('.temp'):
                    try:
                        item_path = os.path.join(tmp_path, item)
                        if os.path.isfile(item_path):
                            size = os.path.getsize(item_path)
                            if size > 0:
                                files.append((item_path, size, True))
                                total += size
                    except:
                        pass
        except:
            pass
    return files, total


def scan_memory_dump():
    """扫描内存转储文件"""
    dump_files = [
        r'C:\MEMORY.DMP',
        r'C:\Windows\MEMORY.DMP',
        r'C:\Windows\Minidump',
    ]

    files = []
    total = 0
    for dump_path in dump_files:
        if not os.path.exists(dump_path):
            continue
        if os.path.isdir(dump_path):
            size = get_size(dump_path)
            if size > 0:
                files.append((dump_path, size, False))
                total += size
        else:
            try:
                size = os.path.getsize(dump_path)
                files.append((dump_path, size, True))
                total += size
            except:
                pass
    return files, total


def scan_recent_docs():
    """扫描最近文档记录"""
    recent_path = os.path.join(os.environ.get('USERPROFILE', ''), 'AppData', 'Roaming', 'Microsoft', 'Windows', 'Recent')
    if not os.path.exists(recent_path):
        return [], 0

    # .lnk 文件通常很小，但还是可以清理
    files = []
    total = 0
    try:
        for item in os.listdir(recent_path):
            item_path = os.path.join(recent_path, item)
            if os.path.isfile(item_path) and item.lower().endswith('.lnk'):
                try:
                    size = os.path.getsize(item_path)
                    files.append((item_path, size, True))
                    total += size
                except:
                    pass
    except:
        pass
    return files, total


def scan_appdata_cache():
    """扫描 AppData 中的常见缓存文件夹"""
    user_profile = os.environ.get('USERPROFILE', '')
    cache_folders = [
        os.path.join(user_profile, 'AppData', 'Local', 'Microsoft', 'Windows', 'INetCache'),
        os.path.join(user_profile, 'AppData', 'Local', 'Microsoft', 'Internet Explorer', 'Cache'),
    ]

    files = []
    total = 0
    for folder in cache_folders:
        if not os.path.exists(folder):
            continue
        size = get_size(folder)
        if size > 0:
            files.append((folder, size, False))
            total += size
    return files, total


# 扫描任务注册表：分类标识 -> (显示名称, 扫描函数, 需要管理员)
SCAN_TASKS = [
    ('temp_user',       '用户临时文件 (%TEMP%)',          scan_temp_user,       False),
    ('temp_windows',    '系统临时文件 (Windows\\Temp)',    scan_windows_temp,    True),
    ('prefetch',        '预读取文件 (Prefetch)',           scan_prefetch,        True),
    ('thumbcache',      '缩略图缓存',                     scan_thumbcache,      False),
    ('browser_cache',   '浏览器缓存',                     scan_browser_cache,   False),
    ('recycle_bin',     '回收站',                         scan_recycle_bin,     False),
    ('update_cache',    'Windows 更新缓存',               scan_update_cache,    True),
    ('delivery_opt',    'Delivery Optimization 缓存',     scan_delivery_opt,    True),
    ('log_files',       '系统日志文件 (.log)',             scan_log_files,       False),
    ('tmp_files',       '临时文件 (.tmp)',                 scan_tmp_files,       False),
    ('memory_dump',     '内存转储文件 (.dmp)',            scan_memory_dump,     True),
    ('recent_docs',     '最近文档记录',                   scan_recent_docs,     False),
    ('appdata_cache',   'AppData 缓存',                   scan_appdata_cache,   False),
]


def get_category_info(cat_id):
    """根据分类ID获取显示名称和是否需要管理员"""
    for task_id, name, _, need_admin in SCAN_TASKS:
        if task_id == cat_id:
            return name, need_admin
    return cat_id, False


def scan_all(selected_categories, progress_callback=None):
    """
    扫描选中的分类
    selected_categories: list of category IDs
    progress_callback: function(current, total, category_name) 用于更新进度
    Returns: dict { cat_id: { 'name': str, 'files': list, 'size': int } }
    """
    results = {}

    # 过滤出选中且在当前系统有效的任务
    tasks_to_scan = [t for t in SCAN_TASKS if t[0] in selected_categories]
    total_tasks = len(tasks_to_scan)

    for i, (cat_id, display_name, scan_func, need_admin) in enumerate(tasks_to_scan):
        if progress_callback:
            progress_callback(i, total_tasks, display_name)

        try:
            files, total_size = scan_func()
            results[cat_id] = {
                'name': display_name,
                'files': files,
                'size': total_size,
                'count': len(files),
                'need_admin': need_admin,
            }
        except Exception as e:
            results[cat_id] = {
                'name': display_name,
                'files': [],
                'size': 0,
                'count': 0,
                'need_admin': need_admin,
                'error': str(e),
            }

    if progress_callback:
        progress_callback(total_tasks, total_tasks, '扫描完成')

    return results
