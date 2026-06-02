"""
C盘清理工具 - 清理模块
执行删除操作，报告进度和结果
"""

import os
import shutil
import ctypes
import time
from pathlib import Path


def delete_file_or_folder(path, is_file):
    """安全删除单个文件或文件夹"""
    try:
        if is_file:
            os.remove(path)
        else:
            shutil.rmtree(path, ignore_errors=True)
        return True, None
    except PermissionError as e:
        # 尝试强制修改属性后删除
        try:
            if is_file:
                os.chmod(path, 0o777)
                os.remove(path)
            else:
                os.chmod(path, 0o777)
                shutil.rmtree(path, ignore_errors=True)
            return True, None
        except Exception as e2:
            return False, f"权限不足 (需要管理员权限): {e2}"
    except FileNotFoundError:
        return True, None  # 已经被删了，算成功
    except OSError as e:
        return False, f"文件被占用: {e}"
    except Exception as e:
        return False, str(e)


def empty_recycle_bin():
    """清空回收站（需要管理员权限）"""
    try:
        # 使用 SHEmptyRecycleBin API
        ctypes.windll.shell32.SHEmptyRecycleBinW(0, None, 0)
        return True, None
    except Exception as e:
        return False, f"清空回收站失败: {e}"


def clean_category(cat_id, category_data, progress_callback=None):
    """
    清理指定分类的文件
    cat_id: 分类ID
    category_data: scanner 返回的分类数据
    progress_callback: function(current, total, file_path)
    Returns: { 'success_count': int, 'fail_count': int, 'total_freed': int, 'errors': list }
    """
    files = category_data.get('files', [])
    total = len(files)
    success_count = 0
    fail_count = 0
    total_freed = 0
    errors = []

    # 回收站特殊处理
    if cat_id == 'recycle_bin':
        ok, err = empty_recycle_bin()
        if ok:
            success_count = len(files)
            total_freed = category_data.get('size', 0)
        else:
            fail_count = len(files)
            errors.append(err)
        if progress_callback:
            progress_callback(1, 1, '回收站')
        return {
            'success_count': success_count,
            'fail_count': fail_count,
            'total_freed': total_freed,
            'errors': errors,
        }

    for i, file_info in enumerate(files):
        if len(file_info) >= 3:
            path = file_info[0]
            size = file_info[1]
            is_file = file_info[2]
        else:
            continue

        if progress_callback:
            progress_callback(i, total, os.path.basename(path) if is_file else os.path.basename(os.path.dirname(path)))

        ok, err = delete_file_or_folder(path, is_file)
        if ok:
            success_count += 1
            total_freed += size
        else:
            fail_count += 1
            errors.append(f"{os.path.basename(path)}: {err}")

    return {
        'success_count': success_count,
        'fail_count': fail_count,
        'total_freed': total_freed,
        'errors': errors,
    }


def clean_all(scan_results, progress_callback=None, file_callback=None):
    """
    清理所有扫描结果中的文件
    scan_results: scan_all() 的返回值
    progress_callback: function(current, total, category_name)
    file_callback: function(current, total, filename)
    Returns: dict { cat_id: cleanup_result }
    """
    results = {}
    total_cats = len(scan_results)

    for i, (cat_id, cat_data) in enumerate(scan_results.items()):
        if progress_callback:
            progress_callback(i, total_cats, cat_data.get('name', cat_id))

        result = clean_category(cat_id, cat_data, progress_callback=file_callback)
        results[cat_id] = result

    return results
