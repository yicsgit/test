# 3个浏览器并发打开百度网站，每个浏览器打开一个不同的页面，并等待10s
import time
import random
import threading
from playwright.sync_api import sync_playwright

def open_browser():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,
            executable_path="C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"
        )
        page = browser.new_page()
        page.goto("https://www.baidu.com")
        print("页面打开")
        time.sleep(random.randint(10, 30))
        browser.close()
        print("浏览器关闭")


if __name__ == "__main__":
    threads = []
    for i in range(3):
        thread = threading.Thread(target=open_browser)
        thread.start()
        threads.append(thread)
    for thread in threads:
        thread.join()
    print("所有线程完成")
