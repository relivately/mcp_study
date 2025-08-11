# db_utils.py
import pymysql

def get_connection():
    """获取数据库连接"""
    return pymysql.connect(  #这里填入你的数据库，进行连接
        host="localhost",
        port=3306,
        user="root",
        password="root",
        database="miniprogram",  # 你的数据库名
        charset='utf8mb4'
    )

def query(sql, params=None):
    """执行查询语句，返回所有结果"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(sql, params or ())
    result = cursor.fetchall()
    cursor.close()
    conn.close()
    return result
