from playwright.sync_api import Playwright, sync_playwright, expect


def run(playwright: Playwright) -> None:
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    page.goto("https://mms.pinduoduo.com/login/")
    # 等待30s，手动滑动验证码到正确位置
    page.wait_for_timeout(30000)
    page.get_by_text("账号登录").click()
    page.wait_for_timeout(3000)
    page.get_by_role("textbox", name="请输入账号名/手机号").click()
    page.wait_for_timeout(3000)
    page.get_by_role("textbox", name="请输入账号名/手机号").fill("睦格优品家装官方旗舰店王娟")
    page.wait_for_timeout(3000)
    page.get_by_role("textbox", name="请输入密码").click()
    page.wait_for_timeout(3000)
    page.get_by_role("textbox", name="请输入密码").fill("Muge5516")
    page.wait_for_timeout(3000)
    page.get_by_test_id("beast-core-button").click()
    page.wait_for_timeout(3000)
    # 如果出现弹窗，就点击关闭，否则继续执行
    if page.locator(".ICN_outerWrapper_5-155-0.MDL_headerCloseIcon_5-155-0 > path").is_visible():
        page.locator(".ICN_outerWrapper_5-155-0.MDL_headerCloseIcon_5-155-0 > path").click()
    page.wait_for_timeout(3000)
    page.locator("[id=\"__msfe__side-nav_item_101\"]").get_by_role("link", name="订单查询").click()
    page.wait_for_timeout(30000)

    # ---------------------
    context.close()
    browser.close()


with sync_playwright() as playwright:
    run(playwright)
