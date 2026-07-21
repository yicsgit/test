#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
  拼多多商家后台 多店铺并发自动化 - Playwright 版
=============================================================================
  功能：
    1. 同时启动2个完全隔离的浏览器环境，登录2个不同拼多多店铺
    2. 店铺1登录后点击【订单查询】，店铺2登录后点击【订单开票】
    3. 环境100%隔离：绝不串号、绝不顶号、Cookie互不干扰
    4. 登录状态持久化：首次手动过验证后，下次启动自动免登录
    5. 内置全套防风控策略，降低平台检测概率
  对应原单店脚本改造点：
    - 固定等待→随机真人延迟，避免机械操作风控
    - 单浏览器→多隔离上下文并发，资源占用更低
    - 新增会话保存，无需每次重复登录/过验证码
=============================================================================
"""
import asyncio
import random
import os
from playwright.async_api import async_playwright, BrowserContext, Page

# ============================================================
# 【仅需修改这里】店铺配置区
# ============================================================
# 2个店铺配置：账号、密码、登录后要点击的菜单
ACCOUNTS = [
    {
        "username": "睦格优品家装官方旗舰店王娟",
        "password": "Muge5516",
        "action": "订单查询"  # 第一个店铺点订单查询
    },
    {
        "username": "第二个店铺的账号",
        "password": "第二个店铺的密码",
        "action": "订单开票"  # 第二个店铺点订单开票
    }
]

# 拼多多商家后台登录地址
LOGIN_URL = "https://mms.pinduoduo.com/login/"

# 登录会话保存目录：每个店铺单独存，实现永久免登录
SESSION_DIR = "./pdd_shop_sessions"
os.makedirs(SESSION_DIR, exist_ok=True)

# 并发数：2个店铺就设2，后续扩展可控制同时运行的店铺数量
MAX_CONCURRENT = 2
# ============================================================


# ============================================================
# 【工具函数】通用防风控、模拟真人操作
# ============================================================
async def human_like_delay(min_sec: float = 1, max_sec: float = 3):
    """
    模拟真人操作的随机等待，代替固定的3秒等待
    原脚本固定wait 3秒太机械，容易被风控识别，随机延迟更像真人
    """
    delay = random.uniform(min_sec, max_sec)
    await asyncio.sleep(delay)


def create_shop_fingerprint(index: int) -> dict:
    """
    为每个店铺生成独立的浏览器指纹
    核心作用：让平台认为每个店铺是不同的电脑、不同的用户在操作，降低风控
    """
    # 不同的屏幕分辨率，模拟不同显示器
    window_sizes = [
        {"width": 1366, "height": 768},
        {"width": 1440, "height": 900},
        {"width": 1920, "height": 1080},
    ]
    # 不同的语言偏好
    languages = ["zh-CN", "zh-CN,zh"]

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
        // 隐藏自动化标识
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });
        // 补全真实Chrome的原生属性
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
# 【核心业务1：拼多多商家后台登录】
# 完全对应你原单店脚本的登录流程，仅优化为随机延迟+自动判断是否需要登录
# ============================================================
async def login_pdd(page: Page, account: dict):
    """拼多多商家后台登录流程，和你原单店脚本逻辑完全一致"""
    username = account["username"]
    print(f"[账号 {username}] 开始首次登录流程...")

    # 1. 打开登录页（对应你原代码的 page.goto）
    await page.goto(LOGIN_URL, wait_until="domcontentloaded")

    # 2. 等待手动滑动验证码（对应你原代码的30秒等待，加了提示）
    print(f"[账号 {username}] 请在30秒内手动完成滑块验证码")
    await page.wait_for_timeout(30000)

    # 3. 点击「账号登录」（对应你原代码的 get_by_text("账号登录").click()）
    try:
        await page.get_by_text("账号登录").click()
        await human_like_delay(1, 2)
        print(f"[账号 {username}] 已切换到账号密码登录")
    except Exception as e:
        print(f"[账号 {username}] 切换账号登录失败：{e}")

    # 4. 输入账号（对应你原代码的账号输入）
    try:
        account_input = page.get_by_role("textbox", name="请输入账号名/手机号")
        await account_input.click()
        await human_like_delay(0.5, 1)
        # 逐字输入，模拟真人打字，不是一次性粘贴
        for char in account["username"]:
            await page.keyboard.type(char)
            await asyncio.sleep(random.uniform(0.08, 0.15))
        print(f"[账号 {username}] 账号已输入")
        await human_like_delay(1, 2)
    except Exception as e:
        print(f"[账号 {username}] 找不到账号输入框：{e}")

    # 5. 输入密码（对应你原代码的密码输入）
    try:
        pwd_input = page.get_by_role("textbox", name="请输入密码")
        await pwd_input.click()
        await human_like_delay(0.5, 1)
        for char in account["password"]:
            await page.keyboard.type(char)
            await asyncio.sleep(random.uniform(0.08, 0.15))
        print(f"[账号 {username}] 密码已输入")
        await human_like_delay(1, 2)
    except Exception as e:
        print(f"[账号 {username}] 找不到密码输入框：{e}")

    # 6. 点击登录按钮（对应你原代码的 get_by_test_id("beast-core-button").click()）
    try:
        await page.get_by_test_id("beast-core-button").click()
        print(f"[账号 {username}] 已点击登录按钮")
        await human_like_delay(3, 5)  # 等待登录跳转
    except Exception as e:
        print(f"[账号 {username}] 点击登录失败：{e}")

    # 7. 关闭登录后的弹窗（对应你原代码的弹窗关闭逻辑）
    try:
        close_btn = page.locator(".ICN_outerWrapper_5-155-0.MDL_headerCloseIcon_5-155-0 > path")
        if await close_btn.is_visible():
            await close_btn.click()
            print(f"[账号 {username}] 已关闭弹窗")
            await human_like_delay(1, 2)
    except Exception:
        pass  # 没有弹窗就跳过


# ============================================================
# 【核心业务2：登录后点击对应菜单】
# 店铺1点订单查询，店铺2点订单开票
# ============================================================
async def click_target_menu(page: Page, action: str, username: str):
    """登录成功后，点击对应侧边栏菜单"""
    print(f"[账号 {username}] 开始点击【{action}】菜单")
    await human_like_delay(2, 4)  # 等待后台页面完全加载

    try:
        # 用文本定位菜单，兼容后台改版，比固定ID更稳定
        menu_item = page.get_by_text(action, exact=False).first
        await menu_item.wait_for(state="visible", timeout=20000)
        await human_like_delay(0.5, 1.5)
        await menu_item.click()
        await human_like_delay(3, 5)  # 等待菜单页面加载
        print(f"[账号 {username}] 【{action}】页面打开成功")
    except Exception as e:
        print(f"[账号 {username}] 未找到【{action}】菜单：{e}")


# ============================================================
# 【单店铺完整工作流】每个店铺独立执行一套，完全隔离不冲突
# ============================================================
async def single_shop_workflow(index: int, account: dict, semaphore: asyncio.Semaphore):
    """
    单个店铺的完整流程：
    1. 创建独立浏览器环境（隔离核心，不会串号）
    2. 判断是否需要登录（有历史会话就免登录）
    3. 执行菜单点击操作
    """
    # 并发锁，控制同时运行的店铺数量
    async with semaphore:
        username = account["username"]
        action = account["action"]
        # 每个店铺单独的会话文件，登录状态互不影响
        session_file = os.path.join(SESSION_DIR, f"pdd_shop_{index}.json")

        print(f"\n{'='*55}")
        print(f"[店铺 {index+1}] 启动 | 账号：{username} | 操作：{action}")
        print(f"{'='*55}")

        # 错开启动时间，避免两个店铺同时登录触发风控
        await asyncio.sleep(index * random.uniform(3, 5))

        async with async_playwright() as p:
            # 1. 启动Chrome浏览器
            browser = await p.chromium.launch(
                headless=False,  # False=显示浏览器窗口方便看效果，True=后台静默运行
                args=[
                    "--disable-blink-features=AutomationControlled",  # 核心：隐藏自动化标识
                    "--no-sandbox"
                ]
            )

            # 2. 【核心隔离】为当前店铺创建独立浏览器环境
            # 每个环境有独立的Cookie、缓存、指纹，相当于一台独立的电脑
            # 两个店铺的环境完全互不干扰，绝不会顶号、串号
            fingerprint = create_shop_fingerprint(index)
            context = await browser.new_context(
                **fingerprint,
                # 如果之前登录过，直接加载历史会话，免登录
                storage_state=session_file if os.path.exists(session_file) else None
            )

            # 3. 注入反检测脚本
            await add_anti_detect_script(context)

            # 4. 打开新标签页
            page = await context.new_page()

            try:
                # 5. 判断是否需要登录：没有历史会话就执行登录
                if not os.path.exists(session_file):
                    await login_pdd(page, account)
                    # 登录成功后保存会话，下次启动直接免登录，不用再滑验证码
                    await context.storage_state(path=session_file)
                    print(f"[店铺 {index+1}] 登录状态已保存，下次启动免登录")
                else:
                    # 已有登录态，直接打开后台首页，不用重复登录
                    await page.goto(LOGIN_URL, wait_until="domcontentloaded")
                    print(f"[店铺 {index+1}] 已加载历史登录状态，免登录直接进入后台")
                    # 进入后台后也检查一下有没有弹窗，有就关
                    try:
                        close_btn = page.locator(".ICN_outerWrapper_5-155-0.MDL_headerCloseIcon_5-155-0 > path")
                        if await close_btn.is_visible():
                            await close_btn.click()
                            await human_like_delay(1, 2)
                    except Exception:
                        pass

                # 6. 点击对应目标菜单（订单查询/订单开票）
                await click_target_menu(page, action, username)
                print(f"[店铺 {index+1}] ✅ 全部操作执行完成")

                # 操作完成后保留30秒窗口，方便你查看效果，之后自动关闭
                await asyncio.sleep(30)

            except Exception as e:
                print(f"[店铺 {index+1}] ❌ 执行异常：{e}")
                # 出错自动截图，方便排查问题
                try:
                    await page.screenshot(path=f"./pdd_error_shop_{index+1}.png", full_page=True)
                    print(f"[店铺 {index+1}] 异常截图已保存：pdd_error_shop_{index+1}.png")
                except Exception:
                    pass
            finally:
                # 关闭浏览器，释放资源
                await browser.close()


# ============================================================
# 【主函数：并发启动所有店铺】
# ============================================================
async def main():
    print("=" * 60)
    print("  拼多多多店铺并发自动化脚本")
    print("=" * 60)
    print(f"  店铺数量：{len(ACCOUNTS)}")
    for i, acc in enumerate(ACCOUNTS):
        print(f"  店铺{i+1}：{acc['username']} → 点击【{acc['action']}】")
    print("=" * 60)
    print("⚠️  首次运行需要手动完成滑块验证码，之后自动免登录")
    print("⚠️  多个浏览器窗口独立运行，不会抢占你的鼠标键盘\n")

    # 并发信号量，控制同时运行的店铺数量
    semaphore = asyncio.Semaphore(MAX_CONCURRENT)

    # 批量创建所有店铺的任务
    tasks = []
    for i, account in enumerate(ACCOUNTS):
        tasks.append(single_shop_workflow(i, account, semaphore))

    # 并发执行所有店铺任务
    await asyncio.gather(*tasks)

    print("\n" + "=" * 60)
    print("  所有店铺操作已全部完成！")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())