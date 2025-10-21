"""
数据模型定义
包含项目和子项目的数据库模型
"""
from datetime import datetime
from typing import List, Optional
import sqlite3
import json
import threading


class Database:
    """数据库管理类 - 线程安全版本"""
    
    def __init__(self, db_path: str = "database.db"):
        self.db_path = db_path
        self._local = threading.local()
        self._lock = threading.RLock()  # 写操作锁
        self.init_db()
    
    def get_connection(self):
        """获取数据库连接（线程本地存储）"""
        if not hasattr(self._local, 'conn') or self._local.conn is None:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            # 启用WAL模式，提升并发性能
            conn.execute('PRAGMA journal_mode=WAL')
            # 设置超时时间
            conn.execute('PRAGMA busy_timeout=5000')  # 5秒
            self._local.conn = conn
        return self._local.conn
    
    def init_db(self):
        """初始化数据库表结构"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # 创建大项目表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT,
                jql_project TEXT,
                jql_model TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 检查并添加jql_project和jql_model字段(如果不存在)
        try:
            cursor.execute("SELECT jql_project, jql_model FROM projects LIMIT 1")
        except sqlite3.OperationalError:
            try:
                cursor.execute("ALTER TABLE projects ADD COLUMN jql_project TEXT")
            except:
                pass
            try:
                cursor.execute("ALTER TABLE projects ADD COLUMN jql_model TEXT")
            except:
                pass
        
        # 创建子项目表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sub_projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                jql_project TEXT,
                jql_model TEXT,
                jql_issuetype TEXT,
                jql_assignee TEXT,
                jql_status TEXT,
                professional_line_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects (id) ON DELETE CASCADE,
                FOREIGN KEY (professional_line_id) REFERENCES professional_lines (id) ON DELETE SET NULL,
                UNIQUE(project_id, name)
            )
        ''')
        
        # 创建专业线配置表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS professional_lines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                jql_value TEXT NOT NULL,
                sort_order INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 检查并添加professional_line_id字段(如果不存在)
        try:
            cursor.execute("SELECT professional_line_id FROM sub_projects LIMIT 1")
        except sqlite3.OperationalError:
            cursor.execute("ALTER TABLE sub_projects ADD COLUMN professional_line_id INTEGER")
        
        # 初始化默认专业线(如果表为空)
        cursor.execute("SELECT COUNT(*) FROM professional_lines")
        if cursor.fetchone()[0] == 0:
            default_lines = [
                ('系统软件', 'membersOf("dep.dss.dev")', 1),
                ('应用软件', '', 2),
                ('电子', '', 3),
                ('结构', '', 4)
            ]
            cursor.executemany(
                "INSERT INTO professional_lines (name, jql_value, sort_order) VALUES (?, ?, ?)",
                default_lines
            )
        
        conn.commit()


class Project:
    """大项目模型"""
    
    def __init__(self, db: Database):
        self.db = db
    
    def create(self, name: str, description: str = "", jql_project: str = "", jql_model: str = "") -> Optional[int]:
        """创建新项目
        
        Args:
            name: 项目名称
            description: 项目描述
            jql_project: 项目配置(Jira空间项目名)
            jql_model: 机型配置
        """
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO projects (name, description, jql_project, jql_model) VALUES (?, ?, ?, ?)",
            (name, description, jql_project, jql_model)
        )
        project_id = cursor.lastrowid
        conn.commit()
        return project_id
    
    def get_all(self) -> List[dict]:
        """获取所有项目"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM projects ORDER BY created_at DESC")
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    
    def get_by_id(self, project_id: int) -> Optional[dict]:
        """根据ID获取项目"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM projects WHERE id = ?", (project_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def update(self, project_id: int, name: str, description: str = "") -> bool:
        """更新项目"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE projects SET name = ?, description = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (name, description, project_id)
        )
        success = cursor.rowcount > 0
        conn.commit()
        return success
    
    def delete(self, project_id: int) -> bool:
        """删除项目(级联删除子项目)"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        success = cursor.rowcount > 0
        conn.commit()
        return success


class SubProject:
    """子项目模型"""
    
    def __init__(self, db: Database):
        self.db = db
    
    def create(self, project_id: int, name: str, jql_config: dict) -> Optional[int]:
        """创建子项目
        
        Args:
            project_id: 所属大项目ID
            name: 子项目名称
            jql_config: JQL配置字典,包含:
                - jql_project: 项目配置
                - jql_model: 机型配置
                - jql_issuetype: 类型配置
                - jql_assignee: 经办人配置
                - jql_status: 状态配置
        """
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO sub_projects 
            (project_id, name, jql_project, jql_model, jql_issuetype, jql_assignee, jql_status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            project_id,
            name,
            jql_config.get('jql_project', ''),
            jql_config.get('jql_model', ''),
            jql_config.get('jql_issuetype', ''),
            jql_config.get('jql_assignee', ''),
            jql_config.get('jql_status', '')
        ))
        sub_project_id = cursor.lastrowid
        conn.commit()
        return sub_project_id
    
    def get_by_project(self, project_id: int) -> List[dict]:
        """获取指定项目的所有子项目"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM sub_projects WHERE project_id = ? ORDER BY created_at DESC",
            (project_id,)
        )
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    
    def get_by_id(self, sub_project_id: int) -> Optional[dict]:
        """根据ID获取子项目"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM sub_projects WHERE id = ?", (sub_project_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def update(self, sub_project_id: int, name: str, jql_config: dict) -> bool:
        """更新子项目"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE sub_projects 
            SET name = ?, jql_project = ?, jql_model = ?, 
                jql_issuetype = ?, jql_assignee = ?, jql_status = ?
            WHERE id = ?
        ''', (
            name,
            jql_config.get('jql_project', ''),
            jql_config.get('jql_model', ''),
            jql_config.get('jql_issuetype', ''),
            jql_config.get('jql_assignee', ''),
            jql_config.get('jql_status', ''),
            sub_project_id
        ))
        success = cursor.rowcount > 0
        conn.commit()
        return success
    
    def delete(self, sub_project_id: int) -> bool:
        """删除子项目"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM sub_projects WHERE id = ?", (sub_project_id,))
        success = cursor.rowcount > 0
        conn.commit()
        return success
    
    def build_jql(self, sub_project_id: int) -> str:
        """根据子项目配置构建完整的JQL查询语句
        
        语法规则:
        1. (project IN (...) OR 机型 in (...)) - 项目和机型用OR连接,外层有括号
        2. (assignee in (...) OR 开发工程师 in (...)) - 经办人和开发工程师用OR连接,外层有括号
        3. 其他条件用AND连接
        """
        sub_project = self.get_by_id(sub_project_id)
        if not sub_project:
            return ""
        
        jql_parts = []
        
        # 1. 项目和机型条件 - 用OR连接,外层有括号
        project_model_parts = []
        if sub_project['jql_project']:
            project_val = sub_project['jql_project'].strip().rstrip(')')
            project_model_parts.append(f"project IN ({project_val})")
        
        if sub_project['jql_model']:
            model_val = sub_project['jql_model'].strip().rstrip(')')
            project_model_parts.append(f"机型 in ({model_val})")
        
        if project_model_parts:
            # 如果只有一个条件,不需要外层括号
            if len(project_model_parts) == 1:
                jql_parts.append(project_model_parts[0])
            else:
                # 多个条件用OR连接,外层加括号
                jql_parts.append(f"({' or '.join(project_model_parts)})")
        
        # 2. 类型条件
        if sub_project['jql_issuetype']:
            jql_parts.append(f"issuetype in ({sub_project['jql_issuetype'].strip()})")
        
        # 3. 经办人和开发工程师条件 - 用OR连接,外层有括号
        if sub_project['jql_assignee']:
            assignee_val = sub_project['jql_assignee'].strip()
            jql_parts.append(f"(assignee in ({assignee_val}) or 开发工程师 in ({assignee_val}))")
        
        # 4. 状态条件
        if sub_project['jql_status']:
            jql_parts.append(f"status in ({sub_project['jql_status'].strip()})")
        
        return " and ".join(jql_parts)


class ProfessionalLine:
    """专业线配置模型"""
    
    def __init__(self, db: Database):
        self.db = db
    
    def create(self, name: str, jql_value: str) -> Optional[int]:
        """创建专业线
        
        Args:
            name: 专业线名称
            jql_value: JQL配置值
        """
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        # 获取当前最大排序号
        cursor.execute("SELECT MAX(sort_order) FROM professional_lines")
        max_order = cursor.fetchone()[0] or 0
        
        cursor.execute(
            "INSERT INTO professional_lines (name, jql_value, sort_order) VALUES (?, ?, ?)",
            (name, jql_value, max_order + 1)
        )
        line_id = cursor.lastrowid
        conn.commit()
        return line_id
    
    def get_all(self) -> List[dict]:
        """获取所有专业线(按排序)"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM professional_lines ORDER BY sort_order")
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    
    def get_by_id(self, line_id: int) -> Optional[dict]:
        """根据ID获取专业线"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM professional_lines WHERE id = ?", (line_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def update(self, line_id: int, name: str, jql_value: str) -> bool:
        """更新专业线"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE professional_lines SET name = ?, jql_value = ? WHERE id = ?",
            (name, jql_value, line_id)
        )
        success = cursor.rowcount > 0
        conn.commit()
        return success
    
    def delete(self, line_id: int) -> bool:
        """删除专业线"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM professional_lines WHERE id = ?", (line_id,))
        success = cursor.rowcount > 0
        conn.commit()
        return success
