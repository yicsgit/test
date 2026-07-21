import re
import json
import urllib.parse
from typing import List, Dict
import requests

# 配置区：替换为目标语雀知识库首页地址
BOOK_URL = "https://www.yuque.com/pengzhiqiang999/xiaokenai"
BASE_DOMAIN = "https://www.yuque.com"
# 知识库空间路径，跟随链接自定义
SPACE_PATH = "pengzhiqiang999/xiaokenai"

def get_page_html(url: str) -> str:
    """模拟浏览器请求，获取页面原始HTML源码"""
    req_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Referer": "https://www.yuque.com/"
    }
    resp = requests.get(url, headers=req_headers, timeout=15)
    resp.raise_for_status()
    return resp.text

def parse_app_data(html_content: str) -> dict:
    """正则提取并解码window.appData全局数据"""
    reg_rule = r'decodeURIComponent\("([^"]+)"\)'
    match_res = re.search(reg_rule, html_content)
    if not match_res:
        raise Exception("页面数据格式变更，未匹配到appData编码字段")
    encode_str = match_res.group(1)
    json_str = urllib.parse.unquote(encode_str)
    return json.loads(json_str)

def filter_article_list(raw_data: dict) -> List[Dict]:
    """从原始数据过滤正文文档，剔除分类标题"""
    # 兼容语雀多版本数据结构
    toc_data = raw_data.get("book",{}).get("toc") or raw_data.get("toc",[])
    article_arr = []
    for node in toc_data:
        # DOC代表正文文章，TITLE为目录分组
        if node.get("type") == "DOC" and node.get("url"):
            article_arr.append({
                "title": node.get("title","无标题文档"),
                "slug": node["url"],
                "full_url": f"{BASE_DOMAIN}/{SPACE_PATH}/{node['url']}"
            })
    return article_arr

def main():
    print(f"开始爬取知识库：{BOOK_URL}\n")
    html = get_page_html(BOOK_URL)
    # print(html)
    source_data = parse_app_data(html)
    # 保存原始全量JSON，方便后续调试字段变更
    with open("app_data_raw.json","w",encoding="utf-8") as f:
        json.dump(source_data,f,ensure_ascii=False,indent=2)
    article_info = filter_article_list(source_data)
    if not article_info:
        print("未抓取到文章，查看app_data_raw.json核对toc字段路径")
        return
    # 控制台打印结果
    print(f"共成功抓取{len(article_info)}篇正文文档：")
    print(f"{'序号':<4}{'文档标题':<42}{'访问链接'}")
    print("-"*110)
    for idx,art in enumerate(article_info,1):
        print(f"{idx:<4}{art['title']:<42}{art['full_url']}")
    # 落地存储：TXT文档清单 + JSON结构化文件
    save_txt_path = r"article_links.txt"
    save_json_path = r"article_links.json"
    with open(save_txt_path,"w",encoding="utf-8") as f:
        for art in article_info:
            f.write(f"{art['title']}\t{art['full_url']}\n")
    with open(save_json_path,"w",encoding="utf-8") as f:
        json.dump(article_info,f,ensure_ascii=False,indent=2)
    print(f"\n✅ 数据落地完成：\n文本清单：{save_txt_path}\n结构化JSON：{save_json_path}")

if __name__ == "__main__":
    main()