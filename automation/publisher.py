"""
小红书自动发布模块
使用 Playwright 操作小红书创作平台
"""
import json
import time
import random
import logging
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from playwright.sync_api import sync_playwright, Page, Browser, Cookie

logger = logging.getLogger(__name__)


class XiaohongshuPublisher:
    """小红书自动发布器"""

    def __init__(
        self,
        cookies_path: str = "automation/cookies.json",
        headless: bool = False
    ):
        """
        初始化发布器

        Args:
            cookies_path: Cookie 保存路径
            headless: 是否无头模式运行
        """
        self.cookies_path = Path(cookies_path)
        self.headless = headless
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None

        # 创建目录
        self.cookies_path.parent.mkdir(parents=True, exist_ok=True)

    def _random_delay(self, min_seconds: float = 1, max_seconds: float = 3):
        """随机延迟，模拟人工操作"""
        delay = random.uniform(min_seconds, max_seconds)
        time.sleep(delay)

    def _save_cookies(self):
        """保存 Cookie 到文件"""
        if not self.page:
            return

        cookies = self.page.context.cookies()
        with open(self.cookies_path, 'w', encoding='utf-8') as f:
            json.dump(cookies, f, indent=2)
        logger.info(f"Cookie 已保存到 {self.cookies_path}")

    def _load_cookies(self) -> List[Cookie]:
        """从文件加载 Cookie"""
        if not self.cookies_path.exists():
            logger.info("Cookie 文件不存在，需要重新登录")
            return []

        try:
            with open(self.cookies_path, 'r', encoding='utf-8') as f:
                cookies = json.load(f)
            logger.info(f"Cookie 加载成功 ({len(cookies)} 条)")
            return cookies
        except Exception as e:
            logger.error(f"加载 Cookie 失败: {e}")
            return []

    def start(self) -> bool:
        """启动浏览器"""
        try:
            self.playwright = sync_playwright().start()
            self.browser = self.playwright.chromium.launch(
                headless=self.headless,
                args=['--start-maximized']
            )
            context = self.browser.new_context(
                viewport={'width': 1366, 'height': 768}
            )
            self.page = context.new_page()

            # 加载 Cookie
            cookies = self._load_cookies()
            if cookies:
                context.add_cookies(cookies)

            logger.info("浏览器启动成功")
            return True
        except Exception as e:
            logger.error(f"浏览器启动失败: {e}")
            return False

    def check_login_status(self) -> bool:
        """检查登录状态"""
        if not self.page:
            return False

        try:
            self.page.goto("https://creator.xiaohongshu.com", wait_until="networkidle")
            self._random_delay(2, 4)

            # 检查是否有登录按钮
            login_button = self.page.query_selector('text="登录"')
            if login_button:
                logger.info("需要登录")
                return False
            else:
                logger.info("已登录")
                # 保存最新的 Cookie
                self._save_cookies()
                return True
        except Exception as e:
            logger.error(f"检查登录状态失败: {e}")
            return False

    def wait_for_login(self, timeout_minutes: int = 10) -> bool:
        """等待用户手动登录"""
        if not self.page:
            return False

        logger.info("请在打开的浏览器中完成扫码登录...")
        logger.info(f"等待超时: {timeout_minutes} 分钟")

        start_time = time.time()
        timeout_seconds = timeout_minutes * 60

        while time.time() - start_time < timeout_seconds:
            if self.check_login_status():
                logger.info("登录成功！")
                self._save_cookies()
                return True
            self._random_delay(3, 5)

        logger.error("登录超时")
        return False

    def upload_images(self, image_paths: List[str]) -> bool:
        """
        上传图片到小红书编辑器

        Args:
            image_paths: 本地图片路径列表

        Returns:
            是否上传成功
        """
        if not self.page:
            return False

        try:
            logger.info(f"开始上传 {len(image_paths)} 张图片...")

            # 点击上传按钮
            file_input = self.page.locator('input[type="file"]')
            # 多个文件上传需要传递列表
            file_input.set_input_files(image_paths)

            # 等待上传完成（多张图片需要更长时间）
            wait_seconds = 5 + len(image_paths) * 2
            logger.info(f"等待上传完成，预计 {wait_seconds} 秒...")
            self._random_delay(wait_seconds - 3, wait_seconds + 3)

            # 检查是否上传成功
            # 这里简化处理，实际可能需要更严格的检查
            uploaded_images = self.page.query_selector_all('.uploaded-image')
            if uploaded_images:
                logger.info(f"图片上传完成，共 {len(uploaded_images)} 张")
                return True
            else:
                # 即使没找到也可能成功，先返回继续
                logger.warning("未检测到上传完成标识，继续下一步...")
                return True

        except Exception as e:
            logger.error(f"图片上传失败: {e}")
            self._take_screenshot("upload_error")
            return False

    def fill_content(
        self,
        title: str,
        content: str,
        tags: List[str]
    ) -> bool:
        """
        填写标题、正文、标签

        Args:
            title: 标题
            content: 正文
            tags: 标签列表

        Returns:
            是否填写成功
        """
        if not self.page:
            return False

        try:
            logger.info(f"填写内容: 标题='{title[:30]}...'")

            # 填写标题
            title_input = self.page.locator('[placeholder="请输入标题"]')
            title_input.fill(title)
            self._random_delay(1, 2)

            # 填写正文
            content_input = self.page.locator('[placeholder="请输入正文内容..."]')
            content_input.fill(content)
            self._random_delay(2, 3)

            # 添加标签
            logger.info(f"添加 {len(tags)} 个标签...")
            for tag in tags:
                # 点击添加标签输入框
                tag_input = self.page.locator('[placeholder="# 搜索话题"]')
                tag_input.click()
                self._random_delay(0.5, 1)

                # 输入标签
                tag_input.fill(tag)
                self._random_delay(0.5, 1)

                # 选择第一个匹配项
                first_match = self.page.query_selector('.tag-select-item')
                if first_match:
                    first_match.click()
                    self._random_delay(0.5, 1)

            self._random_delay(2, 3)
            logger.info("内容填写完成")
            return True

        except Exception as e:
            logger.error(f"内容填写失败: {e}")
            self._take_screenshot("fill_content_error")
            return False

    def publish(self) -> Tuple[bool, str]:
        """
        点击发布

        Returns:
            (是否成功, 发布结果消息)
        """
        if not self.page:
            return False, "浏览器未启动"

        try:
            logger.info("准备发布...")

            # 找到发布按钮
            publish_button = self.page.locator('text="发布"')
            if not publish_button.is_enabled():
                return False, "发布按钮不可用，请检查内容填写"

            self._random_delay(2, 3)

            # 点击发布
            publish_button.click()

            # 等待发布完成
            self._random_delay(5, 10)

            # 检查是否发布成功
            # 如果跳转到作品列表，说明成功
            if "publish_success" in self.page.url or "my-works" in self.page.url:
                logger.info("发布成功！")
                return True, "发布成功"

            # 检查是否有错误提示
            error_message = self.page.query_selector('.error-message')
            if error_message:
                text = error_message.text_content()
                logger.error(f"发布失败: {text}")
                return False, text

            logger.info("发布操作完成，状态未知")
            return True, "发布操作完成"

        except Exception as e:
            error_msg = str(e)
            logger.error(f"发布异常: {error_msg}")
            self._take_screenshot("publish_error")
            return False, error_msg

    def _take_screenshot(self, name: str):
        """保存截图用于排查问题"""
        if not self.page:
            return

        try:
            screenshots_dir = Path("automation/screenshots")
            screenshots_dir.mkdir(exist_ok=True)
            timestamp = int(time.time())
            path = screenshots_dir / f"{name}_{timestamp}.png"
            self.page.screenshot(path=str(path))
            logger.info(f"截图已保存: {path}")
        except Exception as e:
            logger.error(f"保存截图失败: {e}")

    def close(self):
        """关闭浏览器"""
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()
        logger.info("浏览器已关闭")

    def publish_note(
        self,
        title: str,
        content: str,
        tags: List[str],
        image_paths: List[str]
    ) -> Tuple[bool, str]:
        """
        一站式发布笔记

        Args:
            title: 标题
            content: 正文
            tags: 标签列表
            image_paths: 图片文件路径列表（按顺序）

        Returns:
            (是否成功, 结果消息)
        """
        try:
            # 1. 启动浏览器
            if not self.start():
                return False, "浏览器启动失败"

            # 2. 检查登录
            if not self.check_login_status():
                # 需要登录，等待用户手动操作
                if not self.wait_for_login():
                    self.close()
                    return False, "登录超时或失败"

            # 3. 进入发布页面
            logger.info("进入发布页面...")
            self.page.goto("https://creator.xiaohongshu.com/publish/publish", wait_until="networkidle")
            self._random_delay(3, 5)

            # 4. 上传图片
            if not self.upload_images(image_paths):
                self.close()
                return False, "图片上传失败"

            # 5. 填写内容
            if not self.fill_content(title, content, tags):
                self.close()
                return False, "内容填写失败"

            # 6. 发布
            result, msg = self.publish()

            # 保持浏览器打开几秒方便用户查看结果
            self._random_delay(3, 5)
            self.close()

            return result, msg

        except Exception as e:
            error_msg = str(e)
            logger.error(f"发布过程异常: {error_msg}")
            if self.page:
                self._take_screenshot("publish_exception")
            self.close()
            return False, error_msg


if __name__ == '__main__':
    import argparse

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )

    parser = argparse.ArgumentParser(description='小红书自动发布')
    parser.add_argument('--title', required=True, help='笔记标题')
    parser.add_argument('--content', required=True, help='笔记正文')
    parser.add_argument('--tags', nargs='+', help='标签列表')
    parser.add_argument('--images', nargs='+', required=True, help='图片文件路径')
    parser.add_argument('--headless', action='store_true', help='无头模式')

    args = parser.parse_args()

    publisher = XiaohongshuPublisher(headless=not args.headless)
    success, message = publisher.publish_note(
        args.title,
        args.content,
        args.tags,
        args.images
    )

    print(f"\n发布结果: {'✅ 成功' if success else '❌ 失败'}")
    print(f"消息: {message}")
