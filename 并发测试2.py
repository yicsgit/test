# 导入
from DrissionPage import Chromium

# 连接浏览器
browser = Chromium()  
# 获取标签页对象
tab = browser.latest_tab  
# 访问网页
tab.get('https://detail.vip.com/detail-1711576586-6921876885056971082.html')  
# 获取文本框元素对象
ele = tab.ele('x://*[@id="chat-textarea"]')
# 向文本框元素对象输入文本
ele.input('DrissionPage')  
# 点击按钮，上两行的代码可以缩写成这样
tab('x://*[@id="chat-submit-button"]').click()
# 等待10s
browser.wait(3.5, 8.5)
# 获取所有<h3>元素
links = tab.eles('tag:h3')  
# 遍历并打印结果
for link in links:  
    print(link.text)