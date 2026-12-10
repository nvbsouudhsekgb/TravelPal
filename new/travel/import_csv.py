# -*- coding: utf-8 -*-





import csv
from pathlib import Path
import pymysql
import db_config

DATA_DIR=Path(__file__).resolve().parent/'data'
CREATE_SQL={
    'attractions':"""
    CREATE TABLE IF NOT EXISTS ATTRACTIONS(
        id INTEGER AUTO_INCREMENT PRIMARY KEY,
        city VARCHAR(50),name VARCHAR(50),ticket INTEGER,
        hours VARCHAR(50),tags VARCHAR(150),area VARCHAR(50),
        duration DECIMAL(4,1)
        ) DEFAULT CHARSET=utf8mb4
    """,
    'weather': """
        CREATE TABLE IF NOT EXISTS weather (
            id INTEGER AUTO_INCREMENT PRIMARY KEY,
            city VARCHAR(50), date VARCHAR(20), descr VARCHAR(50), temp VARCHAR(50)
        ) DEFAULT CHARSET=utf8mb4
    """,
    'routes': """
        CREATE TABLE IF NOT EXISTS routes (
            id INTEGER AUTO_INCREMENT PRIMARY KEY,
            origin VARCHAR(80), dest VARCHAR(80), mode VARCHAR(20),
            duration VARCHAR(50), cost INTEGER
        ) DEFAULT CHARSET=utf8mb4
    """,
    'flights': """
        CREATE TABLE IF NOT EXISTS flights (
            id INTEGER AUTO_INCREMENT PRIMARY KEY,
            dep VARCHAR(50), arr VARCHAR(50), date VARCHAR(20),
            no VARCHAR(30), price INTEGER, airline VARCHAR(50)
        ) DEFAULT CHARSET=utf8mb4
    """,
    'guides': """
        CREATE TABLE IF NOT EXISTS guides (
            id INTEGER AUTO_INCREMENT PRIMARY KEY,
            city VARCHAR(50), title VARCHAR(120), content TEXT
        ) DEFAULT CHARSET=utf8mb4
    """,
}
COLUMNS={'attractions':['city','name','ticket','hours','tags','area','duration'],
         'weather':['city','date','descr','temp'],
         'routes':['origin','dest','mode','duration','cost'],
         'flights':['dep','arr','date','no','price','airline'],
         'guides':['city','title','content'],}

def read_csv(table):
    path=DATA_DIR/(table+'.csv')
    rows=[]
    with open (path,'r',encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows
def import_table(cur, table):
    """导入一张表：先建表，再清空，再逐行插入。返回插入的行数。"""
    # 1. 建表（如果已经存在就跳过）
    cur.execute(CREATE_SQL[table])

    # 2. 清空旧数据，保证重复运行结果一致
    cur.execute("DELETE FROM " + table)

    # 3. 读 CSV 并逐行插入。列名拼进 SQL 是安全的，因为它们写死在代码里，
    #    不是用户输入；真正的值仍然用 %s 占位符。
    cols = COLUMNS[table]
    col_text = ", ".join(cols)
    marks = ", ".join(["%s"] * len(cols))
    sql = "INSERT INTO " + table + " (" + col_text + ") VALUES (" + marks + ")"

    rows = read_csv(table)
    data = []
    for row in rows:
        values = []
        for c in cols:
            v = row[c]
            # 数字列转成 int / float，文本列转发字符串
            if table == "attractions" and c == "ticket":
                v = int(v)
            elif table == "attractions" and c == "duration":
                v = float(v)
            elif table in ("routes", "flights") and c == "cost":
                v = int(v)
            elif table == "flights" and c == "price":
                v = int(v)
            values.append(v)
        data.append(tuple(values))

    if data:
        cur.executemany(sql, data)
    return len(data)
def main():
    print("开始导入 CSV 到 MySQL 数据库：" + db_config.DB_NAME)
    print("-" * 50)

    conn = pymysql.connect(
        host=db_config.DB_HOST,
        port=db_config.DB_PORT,
        user=db_config.DB_USER,
        password=db_config.DB_PASSWORD,
        database=db_config.DB_NAME,
        charset="utf8mb4",
    )
    try:
        with conn.cursor() as cur:
            for table in db_config.TABLE_NAMES:
                n = import_table(cur, table)
                print("  " + table + "：" + str(n) + " 行")
        conn.commit()
        print("-" * 50)
        print("导入完成！数据快照日期：" + db_config.SNAPSHOT_DATE)
    finally:
        conn.close()


if __name__ == "__main__":
    main()