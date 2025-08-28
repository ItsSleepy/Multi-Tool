#!/usr/bin/env python3
"""
Multi-Purpose Command-Line Utility - GUI Version
A comprehensive desktop application featuring file organization, calculations, and task management.

Features:
- File Management: Organize, clean, and find files
- Advanced Calculator with history
- Task Management system
- System Information and cleanup
- Dark theme with modern interface

Author: GitHub Copilot
Version: 2.0.0 (GUI)
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import os
import sys
import json
import shutil
import hashlib
import glob
import re
import math
import datetime
import platform
import psutil
from pathlib import Path
from collections import defaultdict, Counter
from typing import List, Dict, Any, Optional
import tempfile
import threading

# Configuration
CONFIG_DIR = Path.home() / '.multi_cli'
TASKS_FILE = CONFIG_DIR / 'tasks.json'
CALC_HISTORY_FILE = CONFIG_DIR / 'calc_history.json'
CONFIG_FILE = CONFIG_DIR / 'config.json'

# Ensure config directory exists
CONFIG_DIR.mkdir(exist_ok=True)

class FileOrganizer:
    """Advanced file organization utility"""
    
    def __init__(self):
        self.file_types = {
            'documents': ['.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt'],
            'images': ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.tiff'],
            'videos': ['.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm'],
            'audio': ['.mp3', '.wav', '.flac', '.aac', '.ogg', '.wma'],
            'archives': ['.zip', '.rar', '.7z', '.tar', '.gz', '.bz2'],
            'code': ['.py', '.js', '.html', '.css', '.cpp', '.java', '.c'],
            'spreadsheets': ['.xlsx', '.xls', '.csv', '.ods'],
            'presentations': ['.ppt', '.pptx', '.odp']
        }
    
    def organize_by_type(self, directory: str, preview: bool = False) -> Dict[str, List[str]]:
        """Organize files by their type/extension"""
        directory = Path(directory)
        if not directory.exists():
            raise FileNotFoundError(f"Directory {directory} does not exist")
        
        operations = defaultdict(list)
        
        for file_path in directory.iterdir():
            if file_path.is_file():
                file_type = self._get_file_type(file_path.suffix.lower())
                target_dir = directory / file_type
                
                if not preview:
                    target_dir.mkdir(exist_ok=True)
                    shutil.move(str(file_path), str(target_dir / file_path.name))
                
                operations[file_type].append(file_path.name)
        
        return dict(operations)
    
    def organize_by_date(self, directory: str, preview: bool = False) -> Dict[str, List[str]]:
        """Organize files by creation/modification date"""
        directory = Path(directory)
        operations = defaultdict(list)
        
        for file_path in directory.iterdir():
            if file_path.is_file():
                mtime = datetime.datetime.fromtimestamp(file_path.stat().st_mtime)
                date_folder = mtime.strftime('%Y-%m-%d')
                target_dir = directory / date_folder
                
                if not preview:
                    target_dir.mkdir(exist_ok=True)
                    shutil.move(str(file_path), str(target_dir / file_path.name))
                
                operations[date_folder].append(file_path.name)
        
        return dict(operations)
    
    def organize_by_size(self, directory: str, preview: bool = False) -> Dict[str, List[str]]:
        """Organize files by size categories"""
        directory = Path(directory)
        operations = defaultdict(list)
        
        size_categories = {
            'tiny': (0, 1024),
            'small': (1024, 1024*1024),
            'medium': (1024*1024, 50*1024*1024),
            'large': (50*1024*1024, float('inf'))
        }
        
        for file_path in directory.iterdir():
            if file_path.is_file():
                size = file_path.stat().st_size
                category = self._get_size_category(size, size_categories)
                target_dir = directory / category
                
                if not preview:
                    target_dir.mkdir(exist_ok=True)
                    shutil.move(str(file_path), str(target_dir / file_path.name))
                
                operations[category].append(f"{file_path.name} ({self._format_size(size)})")
        
        return dict(operations)
    
    def clean_directory(self, directory: str, empty_dirs: bool = False, 
                       duplicates: bool = False, preview: bool = False) -> Dict[str, List[str]]:
        """Clean directory by removing empty directories and/or duplicates"""
        directory = Path(directory)
        operations = defaultdict(list)
        
        if empty_dirs:
            empty_directories = self._find_empty_directories(directory)
            for empty_dir in empty_directories:
                if not preview:
                    try:
                        empty_dir.rmdir()
                        operations['removed_empty_dirs'].append(str(empty_dir))
                    except OSError:
                        operations['failed_to_remove'].append(str(empty_dir))
                else:
                    operations['empty_dirs_to_remove'].append(str(empty_dir))
        
        if duplicates:
            duplicate_files = self._find_duplicates(directory)
            for original, duplicates_list in duplicate_files.items():
                for duplicate in duplicates_list:
                    if not preview:
                        try:
                            duplicate.unlink()
                            operations['removed_duplicates'].append(str(duplicate))
                        except OSError:
                            operations['failed_to_remove'].append(str(duplicate))
                    else:
                        operations['duplicates_to_remove'].append(str(duplicate))
        
        return dict(operations)
    
    def find_files(self, pattern: str, directory: str, file_type: str = None, 
                   min_size: int = None, max_size: int = None) -> List[Dict[str, Any]]:
        """Find files matching specific criteria"""
        directory = Path(directory)
        results = []
        
        if '*' in pattern or '?' in pattern:
            matches = directory.glob(f"**/{pattern}")
        else:
            regex = re.compile(pattern, re.IGNORECASE)
            matches = [f for f in directory.rglob("*") if regex.search(f.name)]
        
        for file_path in matches:
            if file_path.is_file():
                stat = file_path.stat()
                
                if file_type and not file_path.suffix.lower() in self.file_types.get(file_type, []):
                    continue
                if min_size and stat.st_size < min_size:
                    continue
                if max_size and stat.st_size > max_size:
                    continue
                
                results.append({
                    'path': str(file_path),
                    'size': stat.st_size,
                    'modified': datetime.datetime.fromtimestamp(stat.st_mtime).isoformat(),
                    'type': self._get_file_type(file_path.suffix.lower())
                })
        
        return results
    
    def _get_file_type(self, extension: str) -> str:
        """Get file type category from extension"""
        for category, extensions in self.file_types.items():
            if extension in extensions:
                return category
        return 'other'
    
    def _get_size_category(self, size: int, categories: Dict[str, tuple]) -> str:
        """Get size category for a file size"""
        for category, (min_size, max_size) in categories.items():
            if min_size <= size < max_size:
                return category
        return 'large'
    
    def _format_size(self, size: int) -> str:
        """Format file size in human-readable format"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.1f}{unit}"
            size /= 1024
        return f"{size:.1f}TB"
    
    def _find_empty_directories(self, directory: Path) -> List[Path]:
        """Find all empty directories"""
        empty_dirs = []
        for dir_path in directory.rglob("*"):
            if dir_path.is_dir() and not any(dir_path.iterdir()):
                empty_dirs.append(dir_path)
        return empty_dirs
    
    def _find_duplicates(self, directory: Path) -> Dict[Path, List[Path]]:
        """Find duplicate files based on content hash"""
        file_hashes = defaultdict(list)
        
        for file_path in directory.rglob("*"):
            if file_path.is_file():
                file_hash = self._get_file_hash(file_path)
                file_hashes[file_hash].append(file_path)
        
        return {files[0]: files[1:] for files in file_hashes.values() if len(files) > 1}
    
    def _get_file_hash(self, file_path: Path) -> str:
        """Calculate MD5 hash of file content"""
        hash_md5 = hashlib.md5()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
        except (IOError, OSError):
            return f"error_{file_path.name}"
        return hash_md5.hexdigest()

class Calculator:
    """Advanced calculator with history and multiple functions"""
    
    def __init__(self):
        self.history = self._load_history()
        self.functions = {
            'sin': math.sin, 'cos': math.cos, 'tan': math.tan,
            'asin': math.asin, 'acos': math.acos, 'atan': math.atan,
            'log': math.log, 'log10': math.log10, 'sqrt': math.sqrt,
            'exp': math.exp, 'abs': abs, 'ceil': math.ceil,
            'floor': math.floor, 'round': round, 'pi': math.pi,
            'e': math.e, 'pow': pow, 'factorial': math.factorial
        }
    
    def evaluate(self, expression: str, precision: int = 10) -> Dict[str, Any]:
        """Evaluate mathematical expression"""
        try:
            expression = expression.replace('^', '**')
            
            safe_dict = {
                "__builtins__": {},
                **self.functions
            }
            
            result = eval(expression, safe_dict)
            
            if isinstance(result, float):
                if precision == 0:
                    result = int(result)
                else:
                    result = round(result, precision)
            
            calculation = {
                'expression': expression,
                'result': result,
                'timestamp': datetime.datetime.now().isoformat()
            }
            self.history.append(calculation)
            self._save_history()
            
            return {
                'success': True,
                'expression': expression,
                'result': result,
                'formatted': str(result)
            }
            
        except Exception as e:
            return {
                'success': False,
                'expression': expression,
                'error': str(e)
            }
    
    def get_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get calculation history"""
        return self.history[-limit:] if limit else self.history
    
    def clear_history(self):
        """Clear calculation history"""
        self.history = []
        self._save_history()
    
    def _load_history(self) -> List[Dict[str, Any]]:
        """Load calculation history from file"""
        try:
            if CALC_HISTORY_FILE.exists():
                with open(CALC_HISTORY_FILE, 'r') as f:
                    return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
        return []
    
    def _save_history(self):
        """Save calculation history to file"""
        try:
            with open(CALC_HISTORY_FILE, 'w') as f:
                json.dump(self.history[-100:], f, indent=2)
        except IOError:
            pass

class TaskManager:
    """Simple task management system"""
    
    def __init__(self):
        self.tasks = self._load_tasks()
        self.next_id = max([t['id'] for t in self.tasks], default=0) + 1
    
    def add_task(self, description: str, priority: str = 'medium', 
                 due_date: str = None) -> Dict[str, Any]:
        """Add a new task"""
        task = {
            'id': self.next_id,
            'description': description,
            'priority': priority.lower(),
            'due_date': due_date,
            'completed': False,
            'created': datetime.datetime.now().isoformat(),
            'completed_date': None
        }
        
        self.tasks.append(task)
        self.next_id += 1
        self._save_tasks()
        
        return task
    
    def list_tasks(self, filter_status: str = 'all', sort_by: str = 'created') -> List[Dict[str, Any]]:
        """List tasks with filtering and sorting"""
        tasks = self.tasks.copy()
        
        if filter_status == 'pending':
            tasks = [t for t in tasks if not t['completed']]
        elif filter_status == 'completed':
            tasks = [t for t in tasks if t['completed']]
        elif filter_status == 'overdue':
            now = datetime.datetime.now()
            tasks = [t for t in tasks if not t['completed'] and t['due_date'] and 
                    datetime.datetime.fromisoformat(t['due_date']) < now]
        
        if sort_by == 'priority':
            priority_order = {'high': 0, 'medium': 1, 'low': 2}
            tasks.sort(key=lambda x: priority_order.get(x['priority'], 1))
        elif sort_by == 'due_date':
            tasks.sort(key=lambda x: x['due_date'] or '9999-12-31')
        elif sort_by == 'created':
            tasks.sort(key=lambda x: x['created'])
        
        return tasks
    
    def complete_task(self, task_id: int) -> bool:
        """Mark task as completed"""
        for task in self.tasks:
            if task['id'] == task_id:
                task['completed'] = True
                task['completed_date'] = datetime.datetime.now().isoformat()
                self._save_tasks()
                return True
        return False
    
    def remove_task(self, task_id: int) -> bool:
        """Remove task"""
        for i, task in enumerate(self.tasks):
            if task['id'] == task_id:
                del self.tasks[i]
                self._save_tasks()
                return True
        return False
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get task statistics"""
        total = len(self.tasks)
        completed = sum(1 for t in self.tasks if t['completed'])
        pending = total - completed
        
        priority_counts = Counter(t['priority'] for t in self.tasks if not t['completed'])
        
        return {
            'total': total,
            'completed': completed,
            'pending': pending,
            'by_priority': dict(priority_counts)
        }
    
    def _load_tasks(self) -> List[Dict[str, Any]]:
        """Load tasks from file"""
        try:
            if TASKS_FILE.exists():
                with open(TASKS_FILE, 'r') as f:
                    return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
        return []
    
    def _save_tasks(self):
        """Save tasks to file"""
        try:
            with open(TASKS_FILE, 'w') as f:
                json.dump(self.tasks, f, indent=2)
        except IOError:
            pass

class SystemUtils:
    """System information and maintenance utilities"""
    
    @staticmethod
    def get_system_info(detailed: bool = False) -> Dict[str, Any]:
        """Get system information"""
        info = {
            'platform': platform.platform(),
            'system': platform.system(),
            'processor': platform.processor(),
            'architecture': platform.architecture()[0],
            'hostname': platform.node(),
            'python_version': platform.python_version()
        }
        
        if detailed:
            try:
                memory = psutil.virtual_memory()
                info['memory'] = {
                    'total': SystemUtils._format_bytes(memory.total),
                    'available': SystemUtils._format_bytes(memory.available),
                    'used': SystemUtils._format_bytes(memory.used),
                    'percentage': memory.percent
                }
                
                disk = psutil.disk_usage('/')
                info['disk'] = {
                    'total': SystemUtils._format_bytes(disk.total),
                    'used': SystemUtils._format_bytes(disk.used),
                    'free': SystemUtils._format_bytes(disk.free),
                    'percentage': (disk.used / disk.total) * 100
                }
                
                info['cpu'] = {
                    'cores': psutil.cpu_count(),
                    'usage': psutil.cpu_percent(interval=1)
                }
                
            except ImportError:
                info['detailed_info'] = 'Install psutil for detailed system information'
        
        return info
    
    @staticmethod
    def cleanup_system(logs: bool = False, temp: bool = False, preview: bool = False) -> Dict[str, List[str]]:
        """Clean up system files"""
        operations = defaultdict(list)
        
        if temp:
            temp_dir = Path(tempfile.gettempdir())
            temp_files = list(temp_dir.glob("*"))
            
            for temp_file in temp_files:
                try:
                    if temp_file.is_file():
                        if not preview:
                            temp_file.unlink()
                        operations['temp_files'].append(str(temp_file))
                    elif temp_file.is_dir() and not any(temp_file.iterdir()):
                        if not preview:
                            temp_file.rmdir()
                        operations['temp_dirs'].append(str(temp_file))
                except (OSError, PermissionError):
                    operations['failed'].append(str(temp_file))
        
        if logs:
            log_patterns = ["*.log", "*.log.*", "*.out", "*.err"]
            search_dirs = [Path.home(), Path.cwd()]
            
            for search_dir in search_dirs:
                for pattern in log_patterns:
                    for log_file in search_dir.glob(pattern):
                        if log_file.is_file():
                            try:
                                if not preview:
                                    log_file.unlink()
                                operations['log_files'].append(str(log_file))
                            except (OSError, PermissionError):
                                operations['failed'].append(str(log_file))
        
        return dict(operations)
    
    @staticmethod
    def _format_bytes(bytes_value: int) -> str:
        """Format bytes in human-readable format"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_value < 1024:
                return f"{bytes_value:.1f} {unit}"
            bytes_value /= 1024
        return f"{bytes_value:.1f} PB"

class MultiToolGUI:
    """Main GUI application"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Multi-Purpose Tool Suite")
        self.root.geometry("1200x800")
        self.root.configure(bg='#1e1e1e')
        
        # Initialize components
        self.file_organizer = FileOrganizer()
        self.calculator = Calculator()
        self.task_manager = TaskManager()
        
        # Variables
        self.current_directory = tk.StringVar(value=str(Path.home()))
        self.calc_expression = tk.StringVar()
        self.calc_result = tk.StringVar()
        
        self.setup_styles()
        self.create_widgets()
        
    def setup_styles(self):
        """Setup custom styles for the application"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure styles for dark theme
        style.configure('Title.TLabel', 
                       background='#1e1e1e', 
                       foreground='#ffffff', 
                       font=('Segoe UI', 16, 'bold'))
        
        style.configure('Section.TLabel', 
                       background='#2d2d2d', 
                       foreground='#ffffff', 
                       font=('Segoe UI', 12, 'bold'))
        
        style.configure('Dark.TFrame', background='#2d2d2d')
        style.configure('Main.TFrame', background='#1e1e1e')
        
        style.configure('Dark.TButton',
                       background='#404040',
                       foreground='#ffffff',
                       borderwidth=1,
                       focuscolor='none')
        
        style.map('Dark.TButton',
                 background=[('active', '#505050')])
        
        style.configure('Action.TButton',
                       background='#0078d4',
                       foreground='#ffffff',
                       borderwidth=1,
                       focuscolor='none')
        
        style.map('Action.TButton',
                 background=[('active', '#106ebe')])
        
        style.configure('Success.TButton',
                       background='#107c10',
                       foreground='#ffffff',
                       borderwidth=1,
                       focuscolor='none')
        
        style.map('Success.TButton',
                 background=[('active', '#0e6b0e')])
        
        style.configure('Warning.TButton',
                       background='#ff8c00',
                       foreground='#ffffff',
                       borderwidth=1,
                       focuscolor='none')
        
        style.map('Warning.TButton',
                 background=[('active', '#e67d00')])
        
        style.configure('Dark.TEntry',
                       background='#404040',
                       foreground='#ffffff',
                       borderwidth=1)
        
        style.configure('Dark.TCombobox',
                       background='#404040',
                       foreground='#ffffff',
                       borderwidth=1)
    
    def create_widgets(self):
        """Create all GUI widgets"""
        # Main container
        main_frame = ttk.Frame(self.root, style='Main.TFrame')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Title
        title_label = ttk.Label(main_frame, text="🛠️ Multi-Purpose Tool Suite", style='Title.TLabel')
        title_label.pack(pady=(0, 20))
        
        # Create notebook for tabs
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # Create tabs
        self.create_file_tab()
        self.create_calculator_tab()
        self.create_tasks_tab()
        self.create_system_tab()
    
    def create_file_tab(self):
        """Create file management tab"""
        file_frame = ttk.Frame(self.notebook, style='Dark.TFrame')
        self.notebook.add(file_frame, text="📁 File Management")
        
        # Directory selection
        dir_frame = ttk.Frame(file_frame, style='Dark.TFrame')
        dir_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(dir_frame, text="Working Directory:", style='Section.TLabel').pack(anchor=tk.W)
        
        dir_entry_frame = ttk.Frame(dir_frame, style='Dark.TFrame')
        dir_entry_frame.pack(fill=tk.X, pady=(5, 0))
        
        dir_entry = ttk.Entry(dir_entry_frame, textvariable=self.current_directory, style='Dark.TEntry')
        dir_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        ttk.Button(dir_entry_frame, text="Browse", command=self.browse_directory, 
                  style='Dark.TButton').pack(side=tk.RIGHT, padx=(5, 0))
        
        # File Organization Section
        org_frame = ttk.LabelFrame(file_frame, text="File Organization", style='Dark.TFrame')
        org_frame.pack(fill=tk.X, padx=10, pady=10)
        
        org_buttons_frame = ttk.Frame(org_frame, style='Dark.TFrame')
        org_buttons_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(org_buttons_frame, text="📂 Organize by Type", 
                  command=lambda: self.organize_files('type'), 
                  style='Action.TButton').pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(org_buttons_frame, text="📅 Organize by Date", 
                  command=lambda: self.organize_files('date'), 
                  style='Action.TButton').pack(side=tk.LEFT, padx=5)
        
        ttk.Button(org_buttons_frame, text="📏 Organize by Size", 
                  command=lambda: self.organize_files('size'), 
                  style='Action.TButton').pack(side=tk.LEFT, padx=5)
        
        ttk.Button(org_buttons_frame, text="👁️ Preview Mode", 
                  command=lambda: self.organize_files('type', preview=True), 
                  style='Dark.TButton').pack(side=tk.RIGHT)
        
        # File Cleaning Section
        clean_frame = ttk.LabelFrame(file_frame, text="Directory Cleanup", style='Dark.TFrame')
        clean_frame.pack(fill=tk.X, padx=10, pady=10)
        
        clean_buttons_frame = ttk.Frame(clean_frame, style='Dark.TFrame')
        clean_buttons_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(clean_buttons_frame, text="🗑️ Remove Empty Dirs", 
                  command=lambda: self.clean_directory(empty_dirs=True), 
                  style='Warning.TButton').pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(clean_buttons_frame, text="🔄 Remove Duplicates", 
                  command=lambda: self.clean_directory(duplicates=True), 
                  style='Warning.TButton').pack(side=tk.LEFT, padx=5)
        
        ttk.Button(clean_buttons_frame, text="🧹 Full Cleanup", 
                  command=lambda: self.clean_directory(empty_dirs=True, duplicates=True), 
                  style='Warning.TButton').pack(side=tk.LEFT, padx=5)
        
        # File Search Section
        search_frame = ttk.LabelFrame(file_frame, text="File Search", style='Dark.TFrame')
        search_frame.pack(fill=tk.X, padx=10, pady=10)
        
        search_input_frame = ttk.Frame(search_frame, style='Dark.TFrame')
        search_input_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(search_input_frame, text="Pattern:", style='Section.TLabel').pack(side=tk.LEFT)
        
        self.search_pattern = tk.StringVar(value="*.py")
        pattern_entry = ttk.Entry(search_input_frame, textvariable=self.search_pattern, 
                                 style='Dark.TEntry', width=20)
        pattern_entry.pack(side=tk.LEFT, padx=(5, 10))
        
        ttk.Button(search_input_frame, text="🔍 Search Files", 
                  command=self.search_files, style='Action.TButton').pack(side=tk.LEFT)
        
        # Results area
        self.create_results_area(file_frame)
    
    def create_calculator_tab(self):
        """Create calculator tab"""
        calc_frame = ttk.Frame(self.notebook, style='Dark.TFrame')
        self.notebook.add(calc_frame, text="🧮 Calculator")
        
        # Calculator input
        input_frame = ttk.Frame(calc_frame, style='Dark.TFrame')
        input_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(input_frame, text="Expression:", style='Section.TLabel').pack(anchor=tk.W)
        
        calc_input_frame = ttk.Frame(input_frame, style='Dark.TFrame')
        calc_input_frame.pack(fill=tk.X, pady=(5, 0))
        
        calc_entry = ttk.Entry(calc_input_frame, textvariable=self.calc_expression, 
                              style='Dark.TEntry', font=('Consolas', 12))
        calc_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        calc_entry.bind('<Return>', lambda e: self.calculate())
        
        ttk.Button(calc_input_frame, text="Calculate", command=self.calculate, 
                  style='Action.TButton').pack(side=tk.RIGHT, padx=(5, 0))
        
        # Result display
        result_frame = ttk.Frame(calc_frame, style='Dark.TFrame')
        result_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(result_frame, text="Result:", style='Section.TLabel').pack(anchor=tk.W)
        
        result_label = ttk.Label(result_frame, textvariable=self.calc_result, 
                                style='Section.TLabel', font=('Consolas', 14, 'bold'))
        result_label.pack(anchor=tk.W, pady=(5, 0))
        
        # Quick functions
        functions_frame = ttk.LabelFrame(calc_frame, text="Quick Functions", style='Dark.TFrame')
        functions_frame.pack(fill=tk.X, padx=10, pady=10)
        
        func_buttons_frame = ttk.Frame(functions_frame, style='Dark.TFrame')
        func_buttons_frame.pack(fill=tk.X, padx=10, pady=10)
        
        functions = [
            ("sin(", "sin("), ("cos(", "cos("), ("tan(", "tan("),
            ("sqrt(", "sqrt("), ("log(", "log("), ("pi", "pi"),
            ("e", "e"), ("factorial(", "factorial(")
        ]
        
        for i, (text, func) in enumerate(functions):
            row = i // 4
            col = i % 4
            btn = ttk.Button(func_buttons_frame, text=text, 
                           command=lambda f=func: self.insert_function(f), 
                           style='Dark.TButton', width=12)
            btn.grid(row=row, column=col, padx=2, pady=2, sticky='ew')
        
        # Configure grid weights
        for i in range(4):
            func_buttons_frame.columnconfigure(i, weight=1)
        
        # History buttons
        history_frame = ttk.Frame(calc_frame, style='Dark.TFrame')
        history_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(history_frame, text="📊 Show History", command=self.show_calc_history, 
                  style='Dark.TButton').pack(side=tk.LEFT)
        
        ttk.Button(history_frame, text="🗑️ Clear History", command=self.clear_calc_history, 
                  style='Warning.TButton').pack(side=tk.LEFT, padx=(5, 0))
        
        # Calculator results area
        self.calc_results = tk.Text(calc_frame, height=15, bg='#404040', fg='#ffffff', 
                                   font=('Consolas', 10), wrap=tk.WORD)
        self.calc_results.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def create_tasks_tab(self):
        """Create task management tab"""
        tasks_frame = ttk.Frame(self.notebook, style='Dark.TFrame')
        self.notebook.add(tasks_frame, text="📋 Task Manager")
        
        # Add task section
        add_frame = ttk.LabelFrame(tasks_frame, text="Add New Task", style='Dark.TFrame')
        add_frame.pack(fill=tk.X, padx=10, pady=10)
        
        add_input_frame = ttk.Frame(add_frame, style='Dark.TFrame')
        add_input_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(add_input_frame, text="Description:", style='Section.TLabel').pack(side=tk.LEFT)
        
        self.task_description = tk.StringVar()
        task_entry = ttk.Entry(add_input_frame, textvariable=self.task_description, 
                              style='Dark.TEntry', width=40)
        task_entry.pack(side=tk.LEFT, padx=(5, 10), fill=tk.X, expand=True)
        
        ttk.Label(add_input_frame, text="Priority:", style='Section.TLabel').pack(side=tk.LEFT)
        
        self.task_priority = tk.StringVar(value="medium")
        priority_combo = ttk.Combobox(add_input_frame, textvariable=self.task_priority, 
                                     values=["low", "medium", "high"], 
                                     style='Dark.TCombobox', width=10, state="readonly")
        priority_combo.pack(side=tk.LEFT, padx=(5, 10))
        
        ttk.Button(add_input_frame, text="➕ Add Task", command=self.add_task, 
                  style='Success.TButton').pack(side=tk.RIGHT)
        
        # Task list controls
        controls_frame = ttk.Frame(tasks_frame, style='Dark.TFrame')
        controls_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(controls_frame, text="Filter:", style='Section.TLabel').pack(side=tk.LEFT)
        
        self.task_filter = tk.StringVar(value="all")
        filter_combo = ttk.Combobox(controls_frame, textvariable=self.task_filter, 
                                   values=["all", "pending", "completed", "overdue"], 
                                   style='Dark.TCombobox', width=12, state="readonly")
        filter_combo.pack(side=tk.LEFT, padx=(5, 10))
        filter_combo.bind('<<ComboboxSelected>>', lambda e: self.refresh_tasks())
        
        ttk.Label(controls_frame, text="Sort:", style='Section.TLabel').pack(side=tk.LEFT)
        
        self.task_sort = tk.StringVar(value="created")
        sort_combo = ttk.Combobox(controls_frame, textvariable=self.task_sort, 
                                 values=["created", "priority", "due_date"], 
                                 style='Dark.TCombobox', width=12, state="readonly")
        sort_combo.pack(side=tk.LEFT, padx=(5, 10))
        sort_combo.bind('<<ComboboxSelected>>', lambda e: self.refresh_tasks())
        
        ttk.Button(controls_frame, text="🔄 Refresh", command=self.refresh_tasks, 
                  style='Dark.TButton').pack(side=tk.LEFT, padx=(10, 0))
        
        ttk.Button(controls_frame, text="📊 Statistics", command=self.show_task_stats, 
                  style='Dark.TButton').pack(side=tk.RIGHT)
        
        # Task list
        self.create_task_list(tasks_frame)
    
    def create_system_tab(self):
        """Create system utilities tab"""
        system_frame = ttk.Frame(self.notebook, style='Dark.TFrame')
        self.notebook.add(system_frame, text="💻 System")
        
        # System info section
        info_frame = ttk.LabelFrame(system_frame, text="System Information", style='Dark.TFrame')
        info_frame.pack(fill=tk.X, padx=10, pady=10)
        
        info_buttons_frame = ttk.Frame(info_frame, style='Dark.TFrame')
        info_buttons_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(info_buttons_frame, text="ℹ️ Basic Info", command=self.show_system_info, 
                  style='Action.TButton').pack(side=tk.LEFT)
        
        ttk.Button(info_buttons_frame, text="📊 Detailed Info", 
                  command=lambda: self.show_system_info(detailed=True), 
                  style='Action.TButton').pack(side=tk.LEFT, padx=(5, 0))
        
        # System cleanup section
        cleanup_frame = ttk.LabelFrame(system_frame, text="System Cleanup", style='Dark.TFrame')
        cleanup_frame.pack(fill=tk.X, padx=10, pady=10)
        
        cleanup_buttons_frame = ttk.Frame(cleanup_frame, style='Dark.TFrame')
        cleanup_buttons_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(cleanup_buttons_frame, text="🗂️ Clean Temp Files", 
                  command=lambda: self.cleanup_system(temp=True), 
                  style='Warning.TButton').pack(side=tk.LEFT)
        
        ttk.Button(cleanup_buttons_frame, text="📝 Clean Log Files", 
                  command=lambda: self.cleanup_system(logs=True), 
                  style='Warning.TButton').pack(side=tk.LEFT, padx=(5, 0))
        
        ttk.Button(cleanup_buttons_frame, text="🧹 Full Cleanup", 
                  command=lambda: self.cleanup_system(temp=True, logs=True), 
                  style='Warning.TButton').pack(side=tk.LEFT, padx=(5, 0))
        
        ttk.Button(cleanup_buttons_frame, text="👁️ Preview Cleanup", 
                  command=lambda: self.cleanup_system(temp=True, logs=True, preview=True), 
                  style='Dark.TButton').pack(side=tk.RIGHT)
        
        # System results area
        self.system_results = tk.Text(system_frame, height=20, bg='#404040', fg='#ffffff', 
                                     font=('Consolas', 10), wrap=tk.WORD)
        self.system_results.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def create_results_area(self, parent):
        """Create results display area for file operations"""
        results_frame = ttk.LabelFrame(parent, text="Results", style='Dark.TFrame')
        results_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create scrollable text widget
        self.results_text = tk.Text(results_frame, height=15, bg='#404040', fg='#ffffff', 
                                   font=('Consolas', 10), wrap=tk.WORD)
        scrollbar = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=self.results_text.yview)
        self.results_text.configure(yscrollcommand=scrollbar.set)
        
        self.results_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def create_task_list(self, parent):
        """Create task list with treeview"""
        list_frame = ttk.LabelFrame(parent, text="Tasks", style='Dark.TFrame')
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create treeview
        columns = ('ID', 'Description', 'Priority', 'Due Date', 'Status')
        self.task_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)
        
        # Define headings
        for col in columns:
            self.task_tree.heading(col, text=col)
            self.task_tree.column(col, width=100)
        
        # Configure column widths
        self.task_tree.column('ID', width=50)
        self.task_tree.column('Description', width=300)
        self.task_tree.column('Priority', width=80)
        self.task_tree.column('Due Date', width=100)
        self.task_tree.column('Status', width=80)
        
        # Scrollbar for treeview
        tree_scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.task_tree.yview)
        self.task_tree.configure(yscrollcommand=tree_scrollbar.set)
        
        self.task_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Task action buttons
        task_actions_frame = ttk.Frame(list_frame, style='Dark.TFrame')
        task_actions_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Button(task_actions_frame, text="✅ Complete", command=self.complete_selected_task, 
                  style='Success.TButton').pack(side=tk.LEFT)
        
        ttk.Button(task_actions_frame, text="🗑️ Remove", command=self.remove_selected_task, 
                  style='Warning.TButton').pack(side=tk.LEFT, padx=(5, 0))
        
        # Load initial tasks
        self.refresh_tasks()
    
    # Event handlers and utility methods
    def browse_directory(self):
        """Open directory browser"""
        directory = filedialog.askdirectory(initialdir=self.current_directory.get())
        if directory:
            self.current_directory.set(directory)
    
    def organize_files(self, method, preview=False):
        """Organize files in the selected directory"""
        directory = self.current_directory.get()
        if not directory or not Path(directory).exists():
            messagebox.showerror("Error", "Please select a valid directory")
            return
        
        try:
            if method == 'type':
                result = self.file_organizer.organize_by_type(directory, preview)
            elif method == 'date':
                result = self.file_organizer.organize_by_date(directory, preview)
            elif method == 'size':
                result = self.file_organizer.organize_by_size(directory, preview)
            
            self.display_results(result, f"Files Organized by {method.title()}" + 
                               (" (Preview)" if preview else ""))
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to organize files: {str(e)}")
    
    def clean_directory(self, empty_dirs=False, duplicates=False, preview=True):
        """Clean the selected directory"""
        directory = self.current_directory.get()
        if not directory or not Path(directory).exists():
            messagebox.showerror("Error", "Please select a valid directory")
            return
        
        if not empty_dirs and not duplicates:
            messagebox.showwarning("Warning", "Select at least one cleanup option")
            return
        
        try:
            result = self.file_organizer.clean_directory(directory, empty_dirs, duplicates, preview)
            self.display_results(result, "Directory Cleanup" + (" (Preview)" if preview else ""))
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to clean directory: {str(e)}")
    
    def search_files(self):
        """Search for files matching the pattern"""
        directory = self.current_directory.get()
        pattern = self.search_pattern.get()
        
        if not directory or not Path(directory).exists():
            messagebox.showerror("Error", "Please select a valid directory")
            return
        
        if not pattern:
            messagebox.showerror("Error", "Please enter a search pattern")
            return
        
        try:
            result = self.file_organizer.find_files(pattern, directory)
            self.display_results(result, f"Found {len(result)} files matching '{pattern}'")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to search files: {str(e)}")
    
    def display_results(self, data, title):
        """Display results in the results text widget"""
        self.results_text.delete(1.0, tk.END)
        
        output = [f"=== {title} ===\n"]
        
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, list):
                    output.append(f"\n{key}:")
                    for item in value:
                        output.append(f"  • {item}")
                else:
                    output.append(f"{key}: {value}")
        elif isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    output.append(f"• {item.get('path', str(item))}")
                    if 'size' in item:
                        output.append(f"  Size: {self.file_organizer._format_size(item['size'])}")
                    if 'modified' in item:
                        output.append(f"  Modified: {item['modified'][:19]}")
                    output.append("")
                else:
                    output.append(f"• {item}")
        else:
            output.append(str(data))
        
        self.results_text.insert(tk.END, "\n".join(output))
    
    def calculate(self):
        """Perform calculation"""
        expression = self.calc_expression.get().strip()
        if not expression:
            return
        
        result = self.calculator.evaluate(expression)
        
        if result['success']:
            self.calc_result.set(f"{result['result']}")
            self.calc_results.insert(tk.END, f"{expression} = {result['result']}\n")
        else:
            self.calc_result.set(f"Error: {result['error']}")
            self.calc_results.insert(tk.END, f"Error in '{expression}': {result['error']}\n")
        
        self.calc_results.see(tk.END)
        self.calc_expression.set("")
    
    def insert_function(self, func):
        """Insert function into calculator expression"""
        current = self.calc_expression.get()
        self.calc_expression.set(current + func)
    
    def show_calc_history(self):
        """Show calculation history"""
        history = self.calculator.get_history()
        self.calc_results.delete(1.0, tk.END)
        
        if history:
            self.calc_results.insert(tk.END, "=== Calculation History ===\n\n")
            for calc in history:
                timestamp = calc['timestamp'][:19].replace('T', ' ')
                self.calc_results.insert(tk.END, 
                    f"[{timestamp}] {calc['expression']} = {calc['result']}\n")
        else:
            self.calc_results.insert(tk.END, "No calculation history available.\n")
    
    def clear_calc_history(self):
        """Clear calculation history"""
        if messagebox.askyesno("Confirm", "Clear all calculation history?"):
            self.calculator.clear_history()
            self.calc_results.delete(1.0, tk.END)
            self.calc_results.insert(tk.END, "Calculation history cleared.\n")
    
    def add_task(self):
        """Add a new task"""
        description = self.task_description.get().strip()
        if not description:
            messagebox.showerror("Error", "Please enter a task description")
            return
        
        priority = self.task_priority.get()
        task = self.task_manager.add_task(description, priority)
        
        self.task_description.set("")
        self.refresh_tasks()
        
        messagebox.showinfo("Success", f"Task added: [{task['id']}] {task['description']}")
    
    def refresh_tasks(self):
        """Refresh the task list"""
        # Clear existing items
        for item in self.task_tree.get_children():
            self.task_tree.delete(item)
        
        # Get filtered and sorted tasks
        filter_status = self.task_filter.get()
        sort_by = self.task_sort.get()
        tasks = self.task_manager.list_tasks(filter_status, sort_by)
        
        # Add tasks to treeview
        for task in tasks:
            status = "✅ Done" if task['completed'] else "⏳ Pending"
            priority_colors = {'high': '🔴', 'medium': '🟡', 'low': '🟢'}
            priority_display = f"{priority_colors.get(task['priority'], '')} {task['priority'].title()}"
            
            due_date = task['due_date'] if task['due_date'] else "No due date"
            
            self.task_tree.insert('', tk.END, values=(
                task['id'],
                task['description'],
                priority_display,
                due_date,
                status
            ))
    
    def complete_selected_task(self):
        """Mark selected task as completed"""
        selection = self.task_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a task to complete")
            return
        
        item = self.task_tree.item(selection[0])
        task_id = int(item['values'][0])
        
        if self.task_manager.complete_task(task_id):
            messagebox.showinfo("Success", f"Task {task_id} marked as completed")
            self.refresh_tasks()
        else:
            messagebox.showerror("Error", f"Task {task_id} not found")
    
    def remove_selected_task(self):
        """Remove selected task"""
        selection = self.task_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a task to remove")
            return
        
        item = self.task_tree.item(selection[0])
        task_id = int(item['values'][0])
        description = item['values'][1]
        
        if messagebox.askyesno("Confirm", f"Remove task '{description}'?"):
            if self.task_manager.remove_task(task_id):
                messagebox.showinfo("Success", f"Task {task_id} removed")
                self.refresh_tasks()
            else:
                messagebox.showerror("Error", f"Task {task_id} not found")
    
    def show_task_stats(self):
        """Show task statistics"""
        stats = self.task_manager.get_statistics()
        
        message = f"""Task Statistics:
        
Total Tasks: {stats['total']}
Completed: {stats['completed']}
Pending: {stats['pending']}

Pending by Priority:"""
        
        for priority, count in stats['by_priority'].items():
            message += f"\n  {priority.title()}: {count}"
        
        messagebox.showinfo("Task Statistics", message)
    
    def show_system_info(self, detailed=False):
        """Show system information"""
        try:
            info = SystemUtils.get_system_info(detailed)
            self.display_system_results(info, f"System Information {'(Detailed)' if detailed else ''}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to get system info: {str(e)}")
    
    def cleanup_system(self, logs=False, temp=False, preview=True):
        """Perform system cleanup"""
        if not logs and not temp:
            messagebox.showwarning("Warning", "Select at least one cleanup option")
            return
        
        try:
            result = SystemUtils.cleanup_system(logs, temp, preview)
            self.display_system_results(result, 
                f"System Cleanup{' (Preview)' if preview else ''}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to cleanup system: {str(e)}")
    
    def display_system_results(self, data, title):
        """Display system results"""
        self.system_results.delete(1.0, tk.END)
        
        output = [f"=== {title} ===\n"]
        
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, dict):
                    output.append(f"\n{key.title()}:")
                    for sub_key, sub_value in value.items():
                        output.append(f"  {sub_key}: {sub_value}")
                elif isinstance(value, list):
                    output.append(f"\n{key}:")
                    for item in value:
                        output.append(f"  • {item}")
                else:
                    output.append(f"{key}: {value}")
        
        self.system_results.insert(tk.END, "\n".join(output))

def main():
    """Main entry point"""
    root = tk.Tk()
    
    # Set icon and additional window properties
    try:
        root.iconbitmap(default='')  # Use default icon
    except:
        pass
    
    app = MultiToolGUI(root)
    
    # Center window on screen
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')
    
    root.mainloop()

if __name__ == '__main__':
    main()
