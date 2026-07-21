import time
from DrissionPage import ChromiumPage


def 获取懒加载元素( 页面, 元素路径,元素超时时间=10,每次最大获取数=-1,):
    """
    :param 页面: 
    :param 元素路径: xpath（x://）
    :param 元素超时时间: 最大运行时间（秒）
    :param 每次最大获取数: 单次最多 元素数据量
    """

    已出现元素 = set()

    无新元素计数 = 0

    while True:

        try:
            当前元素 = 页面.eles(元素路径,timeout=20.0)
        except Exception:
            当前元素 = []

        新元素 = []

        for ele in 当前元素:
            try:
                唯一值 = ele.html
            except Exception:
                continue

            if 唯一值 in 已出现元素:
                continue

            已出现元素.add(唯一值)
            新元素.append(ele)

            if 每次最大获取数 != -1 and len(新元素) >= 每次最大获取数:
                break

        if 新元素:
            无新元素计数 = 0

            for ele in 新元素:
                try:
                    # 滚动元素可见
                    ele.scroll.to_see()
                except Exception:
                    pass

                yield ele

            time.sleep(0.5)
            continue

        # 一次找不到约2秒，所以用  元素超时时间/2  控制等待时间
        连续无新元素次数 = float(元素超时时间)//2
        # 没有新元素
        无新元素计数 += 1

        if 无新元素计数 >= 连续无新元素次数:
            break

        # 关键：真实向下滚动
        页面.run_js("window.scrollBy(0, 800)")
        time.sleep(0.8)
        
        # # 模拟人动行为-如果有风控可以开启-如果有风控可以开启-如果有风控可以开启-如果有风控可以开启
        # import random
        # # 0️⃣ 随机滚动,不是800像素滚动
        # 行为选择 = random.random()

        # # 1️⃣ 正常向下刷（60%）
        # if 行为选择 < 0.6:
        #     距离 = random.randint(300, 900)
        #     页面.run_js(f"window.scrollBy(0, {距离})")
        #     time.sleep(random.uniform(0.6, 1.4))

        # # 2️⃣ 慢慢刷（15%）
        # elif 行为选择 < 0.75:
        #     for _ in range(random.randint(2, 4)):
        #         距离 = random.randint(120, 260)
        #         页面.run_js(f"window.scrollBy(0, {距离})")
        #         time.sleep(random.uniform(0.4, 0.8))

        # # 3️⃣ 回滚一下（10%）
        # elif 行为选择 < 0.85:
        #     距离 = random.randint(150, 400)
        #     页面.run_js(f"window.scrollBy(0, -{距离})")
        #     time.sleep(random.uniform(0.4, 0.9))

        # # 4️⃣ 停下来发呆（10%）
        # elif 行为选择 < 0.95:
        #     time.sleep(random.uniform(3, 6))

        # # 5️⃣ 点一下空白（5%）
        # else:
        #     try:
        #         页面.run_js("""
        #             () => {
        #                 const x = Math.random() * window.innerWidth;
        #                 const y = Math.random() * window.innerHeight;
        #                 document.elementFromPoint(x, y)?.click();
        #             }
        #         """)
        #     except Exception:
        #         pass
        #     time.sleep(random.uniform(0.8, 1.5))
def main(args=None):
    page = ChromiumPage()
    page.get("https://baobao.com")

    tab = page.latest_tab
    获取懒加载元素1=获取懒加载元素(
            页面=tab,
            元素路径='x://div[contains(@class,"tb-pick-content-item")]',
    )
    for 元素 in 获取懒加载元素1:
        print(元素.text)
        print("-" * 50)





def 绝对值(a,b,c):
    from decimal import Decimal
    if c =='+':
        d=Decimal(str(a))+Decimal(str(b))
    elif c =='-':   
        d=Decimal(str(a))-Decimal(str(b))
    elif c =='*':
        d=Decimal(str(a))*Decimal(str(b))
    elif c =='/':
        d=Decimal(str(a))/Decimal(str(b))
    return d


if __name__ == "__main__":
    # main()
    a=绝对值(1,2,'+')
    print(a)