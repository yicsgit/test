#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
  拼多多多店铺并发版（每次重新登录，无登录态缓存）
=============================================================================
  核心改动：
    1. 彻底移除所有登录态保存/免登录逻辑，每次启动都是全新浏览器环境
    2. 每次运行都需要手动完成滑块验证、执行完整登录流程
    3. 保留双店铺环境完全隔离，绝不会串号、顶号、Cookie互通
    4. 保留全套防风控策略，降低平台检测概率
    5. 登录流程100%对齐你原单店脚本的操作步骤
=============================================================================
"""
import asyncio
import random
from playwright.async_api import async_playwright, BrowserContext, Page

# ============================================================
# 【仅需修改这里】店铺配置
# ============================================================
ACCOUNTS = [
    {
        "username": "睦格优品家装官方旗舰店王娟",
        "password": "Muge5516",
        "action": "订单查询"  # 店铺1登录后点击：订单查询
    },
    {
        "username": "第二个店铺的账号",
        "password": "第二个店铺的密码",
        "action": "订单开票"  # 店铺2登录后点击：订单开票
    }
]

# 拼多多商家后台登录地址
LOGIN_URL = "https://mms.pinduoduo.com/login/"
# 最大并发数（2个店铺直接设2即可）
MAX_CONCURRENT = 2
# ============================================================


# ============================================================
# 【工具函数】防风控 + 模拟真人操作
# ============================================================
async def human_like_delay(min_sec: float = 1, max_sec: float = 3):
    """随机延迟，模拟真人操作节奏，避免机械固定间隔触发风控"""
    delay = random.uniform(min_sec, max_sec)
    await asyncio.sleep(delay)


def create_shop_fingerprint(index: int) -> dict:
    """
    每个店铺生成独立且固定的浏览器指纹
    作用：让平台认为两个店铺是两台不同的电脑操作，降低风控概率
    """
    # 不同的屏幕分辨率，模拟不同显示器
    window_sizes = [
        {"width": 1366, "height": 768},
        {"width": 1440, "height": 900},
    ]
    # 不同的浏览器UA
    user_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    ]
    return {
        "viewport": window_sizes[index % len(window_sizes)],
        "user_agent": user_agents[index % len(user_agents)],
        "locale": "zh-CN",
        "timezone_id": "Asia/Shanghai"
    }


async def add_anti_detect_script(context: BrowserContext):
    """注入反检测脚本，隐藏自动化工具特征，避免被平台识别为脚本操作"""
    await context.add_init_script("""
        // 隐藏webdriver自动化标识
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });
        // 补全真实Chrome原生属性
        window.chrome = {
            runtime: {},
            loadTimes: function() {},
            csi: function() {},
            app: {}
        };
    """)


# ============================================================
# 【登录流程】完全对齐你原单店脚本的操作步骤
# ============================================================
async def login_pdd(page: Page, account: dict):
    """拼多多商家后台完整登录流程，和你原单店代码逻辑完全一致"""
    username = account["username"]
    print(f"\n[账号 {username}] 开始登录，请手动完成滑块验证码")

    # 1. 打开登录页（对应原脚本 page.goto）
    await page.goto(LOGIN_URL, wait_until="domcontentloaded")

    # 2. 等待30秒手动滑动验证码（完全对应原脚本的30秒等待）
    await page.wait_for_timeout(30000)

    # 3. 点击「账号登录」（对应原脚本 get_by_text("账号登录").click()）
    try:
        await page.get_by_text("账号登录").click()
        await human_like_delay(1, 2)
    except Exception as e:
        print(f"[账号 {username}] 切换账号登录失败：{e}")

    # 4. 点击账号输入框 + 输入账号
    try:
        account_input = page.get_by_role("textbox", name="请输入账号名/手机号")
        await account_input.click()
        await human_like_delay(0.5, 1)
        # 逐字输入，模拟真人打字，不是一次性粘贴
        for char in account["username"]:
            await page.keyboard.type(char)
            await asyncio.sleep(random.uniform(0.08, 0.15))
        await human_like_delay(1, 2)
        print(f"[账号 {username}] 账号输入完成")
    except Exception as e:
        print(f"[账号 {username}] 账号输入框定位失败：{e}")

    # 5. 点击密码输入框 + 输入密码
    try:
        pwd_input = page.get_by_role("textbox", name="请输入密码")
        await pwd_input.click()
        await human_like_delay(0.5, 1)
        for char in account["password"]:
            await page.keyboard.type(char)
            await asyncio.sleep(random.uniform(0.08, 0.15))
        await human_like_delay(1, 2)
        print(f"[账号 {username}] 密码输入完成")
    except Exception as e:
        print(f"[账号 {username}] 密码输入框定位失败：{e}")

    # 6. 点击登录按钮（对应原脚本 get_by_test_id("beast-core-button").click()）
    try:
        await page.get_by_test_id("beast-core-button").click()
        print(f"[账号 {username}] 已点击登录按钮")
        await human_like_delay(3, 5)  # 等待登录跳转
    except Exception as e:
        print(f"[账号 {username}] 登录按钮点击失败：{e}")

    # 7. 关闭登录后弹窗（完全对应原脚本的弹窗关闭逻辑）
    try:
        close_btn = page.locator(".ICN_outerWrapper_5-155-0.MDL_headerCloseIcon_5-155-0 > path")
        if await close_btn.is_visible():
            await close_btn.click()
            await human_like_delay(1, 2)
            print(f"[账号 {username}] 已关闭弹窗")
    except Exception:
        pass  # 无弹窗直接跳过


# ============================================================
# 【登录后操作】点击对应菜单
# ============================================================
async def click_target_menu(page: Page, action: str, username: str):
    """登录成功后，点击对应侧边栏菜单：订单查询/订单开票"""
    print(f"[账号 {username}] 开始点击【{action}】菜单")
    await human_like_delay(2, 4)  # 等待后台页面加载完成

    try:
        # 用文本定位菜单，兼容后台页面改版
        menu_item = page.get_by_text(action, exact=False).first
        await menu_item.wait_for(state="visible", timeout=20000)
        await human_like_delay(0.5, 1.5)
        await menu_item.click()
        await page.wait_for_load_state("networkidle")  # 等待菜单页面加载完毕
        print(f"[账号 {username}] 【{action}】页面加载完成")
    except Exception as e:
        print(f"[账号 {username}] 菜单点击失败：{e}")


# ============================================================
# 【单店铺完整工作流】每个店铺独立环境，完全隔离
# ============================================================
async def single_shop_workflow(index: int, account: dict, semaphore: asyncio.Semaphore):
    """单个店铺的完整执行流程：新建隔离环境 → 登录 → 点击菜单"""
    # 并发锁，控制同时运行的店铺数量
    async with semaphore:
        username = account["username"]
        action = account["action"]
        # 每个店铺独立指纹
        fingerprint = create_shop_fingerprint(index)

        print(f"\n{'='*55}")
        print(f"[店铺 {index+1}] 启动 | 账号：{username} | 操作：{action}")
        print(f"{'='*55}")

        # 错开启动时间，避免两个店铺同时登录触发风控
        await asyncio.sleep(index * random.uniform(3, 5))

        async with async_playwright() as p:
            # 1. 启动Chrome浏览器（显示窗口，方便手动过验证码）
            browser = await p.chromium.launch(
                headless=False,  # 必须显示窗口，手动滑验证码
                args=[
                    "--disable-blink-features=AutomationControlled",  # 隐藏自动化标识
                    "--no-sandbox"
                ]
            )

            # 2. 【核心隔离】创建独立浏览器上下文
            # 每个店铺一个独立环境，Cookie、缓存、指纹完全隔离，绝不会串号顶号
            context = await browser.new_context(**fingerprint)

            # 3. 注入反检测脚本
            await add_anti_detect_script(context)

            # 4. 打开新标签页
            page = await context.new_page()

            try:
                # 5. 执行完整登录流程（每次都重新登录，无任何登录态缓存）
                await login_pdd(page, account)

                # 6. 登录后点击目标菜单
                await click_target_menu(page, action, username)
                print(f"[店铺 {index+1}] ✅ 全部操作执行完成")

                # 操作完成后保留30秒窗口，方便查看结果
                await asyncio.sleep(30)

            except Exception as e:
                print(f"[店铺 {index+1}] ❌ 执行异常：{e}")
                # 异常自动截图，方便排查问题
                try:
                    await page.screenshot(path=f"./pdd_error_shop_{index+1}.png", full_page=True)
                    print(f"[店铺 {index+1}] 异常截图已保存：pdd_error_shop_{index+1}.png")
                except Exception:
                    pass
            finally:
                # 关闭浏览器，彻底清除所有登录态、缓存
                await browser.close()


# ============================================================
# 【主函数：并发启动所有店铺】
# ============================================================
async def main():
    print("=" * 60)
    print("  拼多多双店铺并发脚本（每次重新登录版）")
    print("=" * 60)
    print(f"  店铺数量：{len(ACCOUNTS)}")
    for i, acc in enumerate(ACCOUNTS):
        print(f"  店铺{i+1}：{acc['username']} → 点击【{acc['action']}】")
    print("=" * 60)
    print("⚠️  每次运行都会打开全新浏览器，需要手动完成滑块验证码")
    print("⚠️  两个店铺环境完全隔离，不会串号、不会顶号\n")

    # 并发控制
    semaphore = asyncio.Semaphore(MAX_CONCURRENT)

    # 批量创建店铺任务，并发执行
    tasks = []
    for i, account in enumerate(ACCOUNTS):
        tasks.append(single_shop_workflow(i, account, semaphore))

    await asyncio.gather(*tasks)

    print("\n" + "=" * 60)
    print("  所有店铺操作已完成")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())