#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
  淘工厂多店铺并发自动化 - Playwright 版本
=============================================================================
  功能：
    1. 同时启动3个完全隔离的浏览器环境，分别登录3个淘工厂店铺
    2. 登录后按配置分别点击【财务】【推广】【商品】菜单
    3. 内置完整防风控策略 + 账号环境完全隔离（绝不串号顶号）
    4. 登录状态持久化：首次登录后自动保存，下次启动免登录
  对比Selenium版本优势：
    - 异步并发，资源占用更低（1个浏览器进程开3个隔离环境，省内存）
    - 原生反自动化检测，风控识别概率更低
    - 不用手动匹配ChromeDriver版本，自动管理内核
=============================================================================
"""
import asyncio
import random
import os
from playwright.async_api import async_playwright, BrowserContext, Page

# ============================================================
# 【配置区】所有需要改的都在这里
# ============================================================
# 店铺账号配置：账号、密码、登录后要执行的操作
ACCOUNTS = [
    {"username": "睦格优品家装官方旗舰店王娟", "password": "Muge5516", "action": "订单查询"}
    # {"username": "15296993699", "password": "muge3699", "action": "推广"},
    # {"username": "18949537546", "password": "123456Muge", "action": "商品"}
]

# 淘工厂商家后台地址
LOGIN_URL = "https://mms.pinduoduo.com/login/"

# 登录会话保存目录（每个店铺单独存，实现免登录）
SESSION_DIR = "./shop_sessions"
os.makedirs(SESSION_DIR, exist_ok=True)

# 最大并发数（3个店铺直接写3，以后扩展到几十上百个可以调小控制并发）
MAX_CONCURRENT = 3
# ============================================================


# ============================================================
# 【工具函数】通用防风控、模拟真人操作
# ============================================================
async def human_like_delay(min_sec: float = 0.5, max_sec: float = 2.0):
    """模拟真人操作的随机等待，防止匀速机械操作被风控"""
    delay = random.uniform(min_sec, max_sec)
    await asyncio.sleep(delay)


async def type_like_human(page: Page, selector: str, text: str):
    """模拟真人逐字打字，不是一下子把内容粘贴进去"""
    # 先点击输入框激活
    await page.click(selector)
    await human_like_delay(0.2, 0.5)
    # 逐字符输入，每个字符随机间隔
    for char in text:
        await page.keyboard.type(char)
        await asyncio.sleep(random.uniform(0.05, 0.15))


def create_anti_detect_config(index: int) -> dict:
    """
    为每个店铺生成独立的浏览器配置，实现指纹隔离+反风控
    核心作用：让平台认为每个店铺是不同的电脑、不同的用户在操作
    """
    # 不同的窗口分辨率，模拟不同显示器
    window_sizes = [
        {"width": 1280, "height": 800},
        {"width": 1366, "height": 768},
        {"width": 1440, "height": 900},
    ]
    # 不同的浏览器语言偏好
    languages = ["zh-CN", "zh-CN,zh", "zh-TW"]

    return {
        "viewport": window_sizes[index % len(window_sizes)],
        "locale": languages[index % len(languages)],
        "timezone_id": "Asia/Shanghai"
    }


async def add_anti_detect_script(context: BrowserContext):
    """
    注入反检测JS脚本，隐藏自动化工具特征
    防止平台通过 navigator.webdriver 等属性识别出是脚本操作
    """
    await context.add_init_script("""
        // 隐藏webdriver标识
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });
        // 补全Chrome原生属性，模拟真实浏览器
        window.chrome = {
            runtime: {},
            loadTimes: function() {},
            csi: function() {},
            app: {}
        };
        // 修复权限检测特征
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications' ?
                Promise.resolve({ state: Notification.permission }) :
                originalQuery(parameters)
        );
    """)


# ============================================================
# 【核心业务1：登录流程】
# ============================================================
async def login_taogongchang(page: Page, account: dict):
    """淘工厂商家后台登录流程，和你原脚本逻辑完全一致"""
    username = account["username"]
    print(f"[账号{username}] 开始登录流程...")

    # 打开登录页面
    await page.goto(LOGIN_URL, wait_until="domcontentloaded")
    await human_like_delay(2, 4)  # 模拟真人等待页面加载

    # ---- 步骤1：切换到账号密码登录 ----
    try:
        # 找到「账号密码登录」按钮并点击
        # await page.get_by_text("账号密码登录", exact=False).click(timeout=10000)
        await page.wait_for_timeout(3000)
        await human_like_delay(1, 2)
        print(f"[账号{username}] 已切换到账号密码登录模式")
    except Exception:
        print(f"[账号{username}] 默认就是密码登录，无需切换")

    # ---- 步骤2：输入账号 ----
    try:
        # 定位账号输入框
        print(f"[账号{username}] 开始定位用户名输入框...")
        username_input = page.get_by_role("textbox", name="请输入账号名/手机号") # input#username"
        await username_input.first.wait_for(state="visible")
        # 真人逐字输入
        await type_like_human(page, username_input.first.selector, username)
        print(f"[账号{username}] 用户名已输入")
        await human_like_delay(0.5, 1.5)
    except Exception as e:
        print(f"[账号{username}] 找不到用户名输入框：{e}")

    # ---- 步骤3：输入密码 ----
    try:
        # 定位密码输入框
        print(f"[账号{username}] 开始定位密码输入框...")
        password_input = page.get_by_role("textbox", name="请输入密码")
        await password_input.first.wait_for(state="visible")
        # 真人逐字输入
        await type_like_human(page, password_input.first.selector, account["password"])
        print(f"[账号{username}] 密码已输入")
        await human_like_delay(0.5, 1.5)
    except Exception as e:
        print(f"[账号{username}] 找不到密码输入框：{e}")

    # ---- 步骤4：处理验证码（滑块/图形，人工处理） ----
    try:
        # 检测页面是否出现验证码相关元素
        captcha_exist = await page.locator("text=验证码, .captcha, .verify, .slider").count()
        if captcha_exist > 0:
            print(f"[账号{username}] ⚠️ 检测到验证码，请手动在浏览器中完成验证")
            # 暂停等待人工处理，处理完按回车继续
            await asyncio.to_thread(input, "验证码处理完成后，在控制台按回车继续：")
    except Exception:
        pass  # 无验证码直接跳过

    # ---- 步骤5：点击登录按钮 ----
    try:
        await human_like_delay(0.3, 0.8)  # 点击前模拟犹豫
        await page.get_by_role("button", name="登录").click(timeout=10000)
        print(f"[账号{username}] 已点击登录按钮")
    except Exception as e:
        print(f"[账号{username}] 找不到登录按钮：{e}")

    # ---- 步骤6：等待登录跳转 ----
    await human_like_delay(3, 6)
    print(f"[账号{username}] 登录流程完成，当前页面：{page.url}")


# ============================================================
# 【核心业务2：登录后菜单点击】
# ============================================================
async def click_menu_item(page: Page, action: str, username: str):
    """登录成功后，点击对应的后台菜单：财务/推广/商品"""
    print(f"[账号{username}] 开始执行【{action}】操作...")
    await human_like_delay(2, 4)  # 等后台页面完全加载

    try:
        # 用文本定位菜单，兼容页面改版
        menu = page.get_by_text(action, exact=False).first
        await menu.wait_for(state="visible", timeout=15000)
        await human_like_delay(0.5, 1.5)
        await menu.click()
        await human_like_delay(2, 5)  # 等待页面跳转
        print(f"[账号{username}] 【{action}】菜单点击成功")
    except Exception as e:
        print(f"[账号{username}] 未找到【{action}】菜单：{e}")


# ============================================================
# 【单店铺完整工作流】每个店铺独立执行一套
# ============================================================
async def shop_workflow(index: int, account: dict, semaphore: asyncio.Semaphore):
    """单个店铺的完整流程：创建隔离环境 → 登录 → 执行业务 → 保存会话"""
    # 并发锁，控制同时运行的店铺数量
    async with semaphore:
        username = account["username"]
        action = account["action"]
        session_file = os.path.join(SESSION_DIR, f"shop_{index}.json")

        print(f"\n{'='*50}")
        print(f"[店铺{index+1}] 启动 | 账号：{username} | 操作：{action}")
        print(f"{'='*50}")

        # 错开启动时间，避免瞬间大量请求触发风控
        await asyncio.sleep(index * random.uniform(2, 4))

        async with async_playwright() as p:
            # 1. 启动Chrome浏览器（只启动1次，里面开多个隔离环境，省资源）
            browser = await p.chromium.launch(
                headless=False,  # False=显示浏览器窗口方便调试，True=后台静默运行
                args=[
                    "--disable-blink-features=AutomationControlled",  # 核心：隐藏自动化标识
                    "--no-sandbox"
                ]
            )

            # 2. 【关键】为当前店铺创建独立浏览器环境（完全隔离，绝不串号）
            # 每个环境有独立的Cookie、缓存、指纹，相当于一台独立的电脑
            context_config = create_anti_detect_config(index)
            context = await browser.new_context(
                **context_config,
                # 如果之前登录过，直接加载会话，免登录
                storage_state=session_file if os.path.exists(session_file) else None
            )

            # 3. 注入反检测脚本
            await add_anti_detect_script(context)

            # 4. 打开新标签页
            page = await context.new_page()

            try:
                # 5. 判断是否需要登录：没有会话文件就执行登录
                if not os.path.exists(session_file):
                    await login_taogongchang(page, account)
                    # 登录成功后保存会话，下次启动直接免登
                    await context.storage_state(path=session_file)
                    print(f"[店铺{index+1}] 登录状态已保存，下次免登录")
                else:
                    # 已有登录态，直接打开后台
                    await page.goto(LOGIN_URL, wait_until="domcontentloaded")
                    print(f"[店铺{index+1}] 已加载历史登录状态，免登录直接进入")

                # 6. 执行对应菜单点击操作
                await click_menu_item(page, action, username)
                print(f"[店铺{index+1}] ✅ 全部操作完成")

                # 操作完成后保留30秒供查看，然后自动关闭
                await asyncio.sleep(30)

            except Exception as e:
                print(f"[店铺{index+1}] ❌ 执行异常：{e}")
                # 异常自动截图，方便排查
                try:
                    await page.screenshot(path=f"./error_shop_{index+1}.png", full_page=True)
                    print(f"[店铺{index+1}] 异常截图已保存：error_shop_{index+1}.png")
                except Exception:
                    pass
            finally:
                # 关闭浏览器释放资源
                await browser.close()


# ============================================================
# 【主函数：并发启动所有店铺】
# ============================================================
async def main():
    print("=" * 60)
    print("  淘工厂多店铺并发自动化 - Playwright版")
    print("=" * 60)
    print(f"  店铺数量：{len(ACCOUNTS)}")
    print(f"  登录地址：{LOGIN_URL}")
    for i, acc in enumerate(ACCOUNTS):
        print(f"  店铺{i+1}：{acc['username']} → 点击【{acc['action']}】")
    print("=" * 60)
    print("⚠️  首次运行需要手动过一次验证码，之后自动免登录")
    print("⚠️  操作完成后浏览器会保留30秒，然后自动关闭\n")

    # 并发信号量，控制同时运行的店铺数量
    semaphore = asyncio.Semaphore(MAX_CONCURRENT)

    # 批量创建所有店铺的任务
    tasks = []
    for i, account in enumerate(ACCOUNTS):
        tasks.append(shop_workflow(i, account, semaphore))

    # 并发执行所有任务
    await asyncio.gather(*tasks)

    print("\n" + "=" * 60)
    print("  所有店铺操作已全部完成！")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())