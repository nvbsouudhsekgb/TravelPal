# -*- coding: utf-8 -*-
import sqlite3
import pandas as pd
from pathlib import Path

# 动态获取 data 文件夹的路径
BASE_DIR = Path(__file__).resolve().parent.parent 
DATA_DIR = BASE_DIR / "data"

# 创建一个全局的内存数据库连接
_conn = sqlite3.connect(':memory:', check_same_thread=False)

def init_db():
    """在启动时，自动把 CSV 文件变成 SQL 表，塞进内存里"""
    tables = ['attractions', 'flights', 'guides', 'routes', 'weather']
    for t in tables:
        csv_path = DATA_DIR / f"{t}.csv"
        if csv_path.exists():
            df = pd.read_csv(csv_path)
            df.to_sql(t, _conn, index=False, if_exists='replace')

# 模块加载时立刻执行初始化
init_db()

def query(sql, params=None):
    """保持和原来完全一样的接口，但底层变成了 SQLite"""
    if params is None:
        params = ()
    
    # MySQL 的占位符是 %s，而 SQLite 的占位符是 ?，自动替换
    sql = sql.replace('%s', '?')
    
    try:
        cursor = _conn.cursor()
        cursor.execute(sql, params)
        
        # 获取列名
        columns = [col[0] for col in cursor.description]
        # 获取所有数据
        rows = cursor.fetchall()
        
        # 转成和原来一样的字典列表格式
        result = [dict(zip(columns, row)) for row in rows]
        return result
    except Exception as e:
        print(f"数据库查询出错: {e}")
        return []

def table_counts():
    """修改一下统计逻辑，适配 SQLite"""
    result = {}
    for name in ['attractions', 'flights', 'guides', 'routes', 'weather']:
        try:
            rows = query(f"SELECT COUNT(*) as n FROM {name}")
            result[name] = rows[0]['n']
        except:
            result[name] = 0
    return result
