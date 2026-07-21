#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
拼多多多店铺并发修复版：持久化用户目录，100%保留登录态
修复点：
1. 改用持久化浏览器上下文，对应Chrome独立用户配置，登录态全量保存
2. 新增登录成功校验：必须跳离登录页才算登录成功，才会保存状态
3. 每个店铺指纹固定不变，避免触发设备校验风控
4. 等待页面完全加载再操作，避免Cookie存不全
"""
import asyncio
import random
import os
from playwright.async_api import async_playwright, Page

# ============================================================
# 配置区
# ============================================================
ACCOUNTS = [
    {
        "username": "睦格优品家装官方旗舰店王娟",
        "password": "Muge5516",
        "action": "订单查询"
    },
    {
        "username": "第二个店铺的账号",
        "password": "第二个店铺的密码",
        "action": "订单开票"
    }
]

LOGIN_URL = "https://mms.pinduoduo.com/login/"
# 每个店铺独立的浏览器数据目录（对应Chrome用户配置文件）
USER_DATA_ROOT = "./pdd_user_data"
os.makedirs(USER_DATA_ROOT, exist_ok=True)

MAX_CONCURRENT = 2
# ============================================================


# ============================================================
# 工具函数
# ============================================================
async def human_like_delay(min_sec=1, max_sec=3):
    await asyncio.sleep(random.uniform(min_sec, max_sec))


def get_fixed_shop_config(index: int) -> dict:
    """【关键】每个店铺固定一套浏览器指纹，永远不变，避免设备校验
    同一个店铺第一次登录用什么参数，之后永远用同一套参数
    """
    # 固定分辨率，每个店铺对应一个，不随机
    window_sizes = [
        {"width": 1366, "height": 768},
        {"width": 1440, "height": 900},
    ]
    # 固定UA，每个店铺对应一个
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


# ============================================================
# 登录流程（修复版：增加登录成功校验）
# ============================================================
async def login_pdd(page: Page, account: dict):
    username = account["username"]
    print(f"[账号 {username}] 首次登录，请手动完成滑块验证...")

    await page.goto(LOGIN_URL, wait_until="networkidle")
    await page.wait_for_timeout(30000)  # 留30秒手动滑验证码

    # 切换账号登录
    try:
        await page.get_by_text("账号登录").click()
        await human_like_delay(1, 2)
    except:
        pass

    # 输入账号
    account_input = page.get_by_role("textbox", name="请输入账号名/手机号")
    await account_input.click()
    await human_like_delay(0.5, 1)
    for char in account["username"]:
        await page.keyboard.type(char)
        await asyncio.sleep(random.uniform(0.08, 0.15))
    await human_like_delay(1, 2)

    # 输入密码
    pwd_input = page.get_by_role("textbox", name="请输入密码")
    await pwd_input.click()
    await human_like_delay(0.5, 1)
    for char in account["password"]:
        await page.keyboard.type(char)
        await asyncio.sleep(random.uniform(0.08, 0.15))
    await human_like_delay(1, 2)

    # 点击登录
    await page.get_by_test_id("beast-core-button").click()

    # 【关键修复】等待登录成功：URL离开登录页，才算真正登录完成
    try:
        await page.wait_for_url(lambda url: "login" not in url, timeout=30000)
        await human_like_delay(3, 5)  # 再等几秒，让所有Cookie、登录态完全加载
        print(f"[账号 {username}] 登录成功，已进入后台")
    except:
        print(f"[账号 {username}] 30秒内未完成登录，请检查是否验证失败")
        return False

    # 关闭弹窗
    try:
        close_btn = page.locator(".ICN_outerWrapper_5-155-0.MDL_headerCloseIcon_5-155-0 > path")
        if await close_btn.is_visible():
            await close_btn.click()
            await human_like_delay(1, 2)
    except:
        pass

    return True


# ============================================================
# 菜单点击逻辑
# ============================================================
async def click_target_menu(page: Page, action: str, username: str):
    print(f"[账号 {username}] 点击【{action}】菜单")
    await human_like_delay(2, 4)
    try:
        menu_item = page.get_by_text(action, exact=False).first
        await menu_item.wait_for(state="visible", timeout=20000)
        await human_like_delay(0.5, 1.5)
        await menu_item.click()
        await page.wait_for_load_state("networkidle")
        print(f"[账号 {username}] 【{action}】页面加载完成")
    except Exception as e:
        print(f"[账号 {username}] 菜单点击失败：{e}")


# ============================================================
# 单店铺工作流（核心修复：持久化浏览器目录）
# ============================================================
async def single_shop_workflow(index: int, account: dict, semaphore: asyncio.Semaphore):
    async with semaphore:
        username = account["username"]
        action = account["action"]
        # 每个店铺对应一个独立的浏览器数据文件夹（永久保存所有登录态）
        user_data_dir = os.path.join(USER_DATA_ROOT, f"shop_{index}")
        os.makedirs(user_data_dir, exist_ok=True)
        # 固定指纹，和店铺一一绑定，永远不变
        fixed_config = get_fixed_shop_config(index)

        print(f"\n{'='*55}")
        print(f"[店铺 {index+1}] 启动 | 账号：{username} | 操作：{action}")
        print(f"{'='*55}")

        # 错开启动时间防风控
        await asyncio.sleep(index * random.uniform(3, 5))

        async with async_playwright() as p:
            # 【核心修复】启动持久化浏览器上下文
            # 等价于给每个店铺开一个独立的Chrome用户配置文件，所有登录态自动保存
            context = await p.chromium.launch_persistent_context(
                user_data_dir=user_data_dir,  # 独立用户目录
                headless=False,
                **fixed_config,  # 固定指纹
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-save-password-bubble"
                ]
            )

            # 注入反检测脚本
            await context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                window.chrome = { runtime: {}, loadTimes: function() {}, csi: function() {}, app: {} };
            """)

            page = context.pages[0] if context.pages else await context.new_page()

            try:
                # 打开后台首页
                await page.goto(LOGIN_URL, wait_until="networkidle")
                await human_like_delay(2, 3)

                # 判断是否已经登录：URL里没有login就是已经登录
                if "login" not in page.url:
                    print(f"[店铺 {index+1}] 免登录成功，直接进入后台")
                    # 关弹窗
                    try:
                        close_btn = page.locator(".ICN_outerWrapper_5-155-0.MDL_headerCloseIcon_5-155-0 > path")
                        if await close_btn.is_visible():
                            await close_btn.click()
                            await human_like_delay(1, 2)
                    except:
                        pass
                else:
                    # 还在登录页，执行首次登录
                    print(f"[店铺 {index+1}] 未检测到登录态，开始首次登录")
                    login_success = await login_pdd(page, account)
                    if not login_success:
                        print(f"[店铺 {index+1}] 登录失败，终止任务")
                        return

                # 执行菜单点击
                await click_target_menu(page, action, username)
                print(f"[店铺 {index+1}] ✅ 全部操作完成")

                await asyncio.sleep(30)

            except Exception as e:
                print(f"[店铺 {index+1}] ❌ 执行异常：{e}")
                try:
                    await page.screenshot(path=f"./pdd_error_{index+1}.png", full_page=True)
                except:
                    pass
            finally:
                await context.close()


# ============================================================
# 主函数
# ============================================================
async def main():
    print("=" * 60)
    print("  拼多多多店铺并发修复版（持久化登录态）")
    print("=" * 60)
    print(f"  店铺数量：{len(ACCOUNTS)}")
    for i, acc in enumerate(ACCOUNTS):
        print(f"  店铺{i+1}：{acc['username']} → 【{acc['action']}】")
    print("=" * 60)
    print("⚠️  首次运行需要手动完成滑块验证，之后永久免登录")
    print("⚠️  登录态保存在 pdd_user_data 文件夹，不要删除\n")

    semaphore = asyncio.Semaphore(MAX_CONCURRENT)
    tasks = []
    for i, account in enumerate(ACCOUNTS):
        tasks.append(single_shop_workflow(i, account, semaphore))
    await asyncio.gather(*tasks)

    print("\n" + "=" * 60)
    print("  所有店铺任务执行完成")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())