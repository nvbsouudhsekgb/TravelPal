# -*- coding: utf-8 -*-
# -*- coding: utf-8 -*-
"""
Created on Tue Dec  8 14:49:14 2026

@author: hajim
"""
import pymysql
from . import db_config
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
def connect():
    conn = pymysql.connect(
        host=db_config.DB_HOST,
        port=db_config.DB_PORT,
        user=db_config.DB_USER,
        password=db_config.DB_PASSWORD,
        database=db_config.DB_NAME,
        charset="utf8mb4",
    )
    return(conn)
def query(sql,params=None):
    if params is None:
        params=()
    conn=connect()
    try:
        with conn.cursor(pymysql.cursors.DictCursor) as cur:
            cur.execute(sql,params)
            rows=cur.fetchall()
        from decimal import Decimal
        from datetime import date, datetime
        clean=[]
        for row in rows:
          item={}
          for key,value in row.items():
            if isinstance(value, Decimal):
                item[key] = float(value)
            elif isinstance(value, (date, datetime)):
               item[key] = value.strftime("%Y-%m-%d")
            else:
              item[key] = value
            clean.append(item)
        return clean
    finally:
        conn.close()
def table_counts():
    result={}
    for name in db_config.TABLE_NAMES:
        rows=query("")
        result[name]=rows[0]['n']
    return result 
    
        
            
