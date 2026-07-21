# 使用提醒:
# 1. xbot包提供软件自动化、数据表格、Excel、日志、AI等功能
# 2. package包提供访问当前应用数据的功能，如获取元素、访问全局变量、获取资源文件等功能
# 3. 当此模块作为流程独立运行时执行main函数
# 4. 可视化流程中可以通过"调用模块"的指令使用此模块

import xbot
from xbot import print, sleep
from .import package
from .package import variables as glv
import pymysql,re
import pandas as pd

def main(args):
    web1 = xbot.web.get_active('chrome')
    select1 = web1.find_by_xpath('//*[@id="tablepress-4_length"]/label/select') 
    select1.select_by_index(3)
    print('已选择100页')
    # data = tbody1.get_value()
    # print(data)
    all_table_data = []
    for page in range(5):
        print(page)
        tbody1 = web1.find_by_xpath('//*[@id="tablepress-4"]/tbody')
        rows = tbody1.find_all_by_xpath('./tr')
        btn1 = web1.find_by_xpath('//*[@id="tablepress-4_next"]')
        web1.wait_load_completed(3)
        for row in rows:
            row_data = []
            cells = row.find_all_by_xpath('./td | ./th')
            for cell in cells:
                # 获取单元格的文本内容，并去除首尾空格
                # row_data = [cell.text.strip() for cell in cells if cell.text.strip()]
                cell_text = cell.get_text().strip()
                # 如果是第一个cell（class属性值等于"column-1"），再额外提取cell的 alt 属性
                if cell.get_attribute('class') == 'column-1':
                    country = cell.find_by_xpath('./img').get_attribute('alt').strip()
                    row_data.append(country)
                # print(cell_text)
                row_data.append(cell_text)
            all_table_data.append(row_data)   
        btn1.click()
    print(all_table_data.append)
    columns = ['country', 'year', 'name', 'director', 'sale']
    df = pd.DataFrame(all_table_data,index=None,columns=columns)
    df['movie_name'] = df['name'].str.split('（').str[0]
    df['score'] = pd.to_numeric(df['name'].str.split('（').str[1].str.replace('）', ''), errors='coerce')
    df['sale'] = df['sale'].replace('↗','')
    df['sale'] = df['sale'].replace('&','')
    df['sale'] = df['sale'].str.replace(' ','').astype(float)
    dic = {'🇨🇳':'中国','🇺🇸':'美国','🇮🇳':'印度','🇯🇵':'日本','🇫🇷':'法国','🇬🇧':'英国','🇫🇮':'芬兰','🇦🇺':'澳大利亚','🇱🇧':'黎巴嫩'}
    df['country_name'] = df['country'].map(dic)
    df = df[['country_name','year','movie_name','director','sale','score']]
    df.to_excel(r"C:\Users\Administrator\Desktop\考试表.xlsx")
    insert_df = [tuple(row) for _, row in df.iterrows()]
    conn = pymysql.connect(host='43.143.30.32',user='yingdao',password='9527',database='ydtest')
    cursor = conn.cursor()
    try:
        table_name ="movie"
        cursor.execute("TRUNCATE TABLE " + table_name)  # 先清空数据表
        insert_query = 'INSERT INTO ' + table_name + ' VALUES (%s,%s,%s,%s,%s,%s,%s)'
        cursor.executemany(insert_query,insert_df)
        conn.commit()
        print("成功上传到Mysql\n")
    except Exception as e:
        print(f"错误:{e}")
        conn.rollback()
    cursor.close()
    conn.close()