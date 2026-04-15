"""
小红书自动评论回复模块
定时轮询评论，调用 Claude API 生成回复并自动发送
"""
import json
import time
import random
import logging
import threading
from pathlib import Path
from typing import List, Dict, Optional, Set
from playwright.sync_api import sync_playwright, Page, Browser
from backend.utils.anthropic_client import AnthropicClient
from backend.config import Config

logger = logging.getLogger(__name__)


# 回复生成提示词
REPLY_PROMPT = """你是小红书博主，需要回复粉丝评论。
请根据博主笔记主题和评论内容，生成一个自然亲切的回复。

要求：
1. 字数不超过 50 字
2. 保持博主的人设风格，亲切自然
3. 如果评论是提问，给出简洁回答
4. 如果评论是赞美，表示感谢
5. 适当使用 emoji，1-2 个足够
6. 口语化，像聊天一样

笔记主题：{topic}
评论内容：{comment}

请直接回复，不要有其他说明："""


class CommentReplier:
    """小红书自动评论回复器"""

    def __init__(
        self,
        cookies_path: str = "automation/cookies.json",
        replied_file: str = "automation/replied_comments.json",
        interval_minutes: int = 30,
        headless: bool = False
    ):
        """
        初始化回复器

        Args:
            cookies_path: Cookie 保存路径
            replied_file: 已回复评论 ID 记录文件
            interval_minutes: 轮询间隔（分钟）
            headless: 是否无头模式
        """
        self.cookies_path = Path(cookies_path)
        self.replied_file = Path(replied_file)
        self.interval_minutes = interval_minutes
        self.headless = headless
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self._stop_flag = threading.Event()

        # 创建目录
        self.cookies_path.parent.mkdir(parents=True, exist_ok=True)

        # 加载已回复评论 ID
        self.replied_ids: Set[str] = self._load_replied_ids()

        # 初始化 AI 客户端（使用已配置的文本生成服务）
        self.ai_client = self._init_ai_client()

    def _init_ai_client(self):
        """初始化 AI 客户端"""
        try:
            from backend.utils.text_client import get_text_chat_client
            from backend.config import Config

            # 加载文本配置
            text_config = Config.load_text_providers_config()
            active_provider = text_config.get('active_provider')
            providers = text_config.get('providers', {})

            if active_provider in providers:
                provider_config = providers[active_provider]
                client = get_text_chat_client(provider_config)
                logger.info(f"AI 客户端初始化成功: {active_provider}")
                return client
            else:
                logger.warning("未找到激活的文本服务商，无法生成回复")
                return None
        except Exception as e:
            logger.error(f"初始化 AI 客户端失败: {e}")
            return None

    def _load_replied_ids(self) -> Set[str]:
        """加载已回复评论 ID"""
        if not self.replied_file.exists():
            return set()

        try:
            with open(self.replied_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return set(data.get('replied_ids', []))
        except Exception as e:
            logger.error(f"加载已回复评论 ID 失败: {e}")
            return set()

    def _save_replied_ids(self):
        """保存已回复评论 ID"""
        data = {
            'replied_ids': list(self.replied_ids),
            'last_updated': time.strftime('%Y-%m-%d %H:%M:%S')
        }
        try:
            with open(self.replied_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"保存已回复评论 ID 失败: {e}")

    def _random_delay(self, min_seconds: float = 1, max_seconds: float = 3):
        """随机延迟，模拟人工操作"""
        delay = random.uniform(min_seconds, max_seconds)
        time.sleep(delay)

    def _take_screenshot(self, page: Page, name: str):
        """保存截图用于排查问题"""
        try:
            screenshots_dir = Path("automation/screenshots")
            screenshots_dir.mkdir(exist_ok=True)
            timestamp = int(time.time())
            path = screenshots_dir / f"{name}_{timestamp}.png"
            page.screenshot(path=str(path))
            logger.info(f"截图已保存: {path}")
        except Exception as e:
            logger.error(f"保存截图失败: {e}")

    def _generate_reply(self, comment_content: str, note_topic: str = "") -> str:
        """调用 AI 生成回复"""
        if not self.ai_client:
            logger.warning("AI 客户端未初始化，无法生成回复")
            return "感谢你的评论❤️"

        prompt = REPLY_PROMPT.format(
            topic=note_topic or "小红书笔记",
            comment=comment_content
        )

        try:
            reply = self.ai_client.generate_text(
                prompt=prompt,
                model="claude-sonnet-4-6",
                temperature=0.8,
                max_output_tokens=100
            )
            # 清理回复（去掉引号等）
            reply = reply.strip().strip('"').strip()
            if len(reply) > 50:
                reply = reply[:47] + "..."
            logger.info(f"生成回复: {reply}")
            return reply
        except Exception as e:
            logger.error(f"生成回复失败: {e}")
            return "感谢支持❤️"

    def _check_login(self, page: Page) -> bool:
        """检查登录状态"""
        try:
            page.goto("https://creator.xiaohongshu.com", wait_until="networkidle")
            self._random_delay(2, 4)

            login_button = page.query_selector('text="登录"')
            if login_button:
                logger.error("未登录，需要重新登录")
                return False
            return True
        except Exception as e:
            logger.error(f"检查登录状态失败: {e}")
            return False

    def _load_cookies(self, page: Page):
        """加载 Cookie"""
        if not self.cookies_path.exists():
            return

        try:
            with open(self.cookies_path, 'r', encoding='utf-8') as f:
                cookies = json.load(f)
            page.context.add_cookies(cookies)
            logger.info(f"Cookie 加载成功 ({len(cookies)} 条)")
        except Exception as e:
            logger.error(f"加载 Cookie 失败: {e}")

    def _get_new_comments(self, page: Page) -> List[Dict]:
        """获取新评论"""
        new_comments = []

        try:
            # 进入评论管理页面
            page.goto("https://creator.xiaohongshu.com/comments", wait_until="networkidle")
            self._random_delay(3, 5)

            # 滚动加载评论（这里简化处理，只看第一页）
            comment_items = page.query_selector_all('.comment-item')

            for item in comment_items:
                # 获取评论 ID
                comment_id = item.get_attribute('data-comment-id') or ''
                if not comment_id:
                    continue

                # 如果已经回复过，跳过
                if comment_id in self.replied_ids:
                    continue

                # 获取评论内容
                content_elem = item.query_selector('.comment-content')
                if not content_elem:
                    continue
                content = content_elem.text_content().strip()

                # 获取笔记标题
                note_elem = item.query_selector('.note-title')
                note_title = note_elem.text_content().strip() if note_elem else ""

                new_comments.append({
                    'id': comment_id,
                    'content': content,
                    'note_title': note_title,
                    'element': item
                })

            logger.info(f"找到 {len(new_comments)} 条新评论")
            return new_comments

        except Exception as e:
            logger.error(f"获取新评论失败: {e}")
            self._take_screenshot(page, "get_comments_error")
            return []

    def _reply_to_comment(self, page: Page, comment_item, reply_text: str) -> bool:
        """回复一条评论"""
        try:
            # 点击评论，展开回复框
            reply_button = comment_item.query_selector('.reply-button')
            if reply_button:
                reply_button.click()
                self._random_delay(1, 2)

            # 找到回复输入框
            reply_input = comment_item.query_selector('.reply-input')
            if not reply_input:
                logger.warning("未找到回复输入框")
                return False

            reply_input.fill(reply_text)
            self._random_delay(0.5, 1)

            # 点击发送
            send_button = comment_item.query_selector('.send-button')
            if send_button:
                send_button.click()
                self._random_delay(1, 2)
                logger.info(f"回复发送成功: {reply_text}")
                return True
            else:
                logger.warning("未找到发送按钮")
                return False

        except Exception as e:
            logger.error(f"回复评论失败: {e}")
            return False

    def poll_and_reply(self):
        """轮询一次并回复新评论"""
        if not self._check_login:
            return False

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                headless=self.headless,
                args=['--start-maximized']
            )
            context = browser.new_context(
                viewport={'width': 1366, 'height': 768}
            )
            page = context.new_page()

            # 加载 Cookie
            self._load_cookies(page)

            # 检查登录
            if not self._check_login(page):
                browser.close()
                return False

            # 获取新评论
            new_comments = self._get_new_comments(page)

            # 回复每一条
            for comment in new_comments:
                reply = self._generate_reply(
                    comment['content'],
                    comment['note_title']
                )
                success = self._reply_to_comment(page, comment['element'], reply)
                if success:
                    self.replied_ids.add(comment['id'])
                    self._save_replied_ids()
                self._random_delay(2, 4)

            browser.close()
            logger.info(f"本次轮询完成，回复了 {len(new_comments)} 条评论")
            return True

    def _run_loop(self):
        """运行轮询循环"""
        logger.info(f"评论回复轮询循环启动，间隔: {self.interval_minutes} 分钟")

        while not self._stop_flag.is_set():
            try:
                logger.info("开始轮询...")
                self.poll_and_reply()
            except Exception as e:
                logger.error(f"轮询异常: {e}")

            # 等待间隔，检查停止标志
            for _ in range(int(self.interval_minutes * 60 / 5)):
                if self._stop_flag.is_set():
                    break
                time.sleep(5)

        logger.info("评论回复轮询循环已停止")

    def start(self):
        """启动后台轮询"""
        if self.running:
            logger.warning("已经在运行中")
            return False

        self.running = True
        self._stop_flag.clear()
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        logger.info("自动回复后台已启动")
        return True

    def stop(self):
        """停止后台轮询"""
        if not self.running:
            return

        self._stop_flag.set()
        if self.thread:
            self.thread.join(timeout=10)
        self.running = False
        logger.info("自动回复后台已停止")

    def get_status(self) -> dict:
        """获取运行状态"""
        return {
            'running': self.running,
            'replied_count': len(self.replied_ids),
            'interval_minutes': self.interval_minutes
        }


if __name__ == '__main__':
    import argparse

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )

    parser = argparse.ArgumentParser(description='小红书自动评论回复')
    parser.add_argument('--interval', type=int, default=30, help='轮询间隔（分钟）')
    parser.add_argument('--headless', action='store_true', help='无头模式')
    parser.add_argument('--once', action='store_true', help='只运行一次轮询')

    args = parser.parse_args()

    replier = CommentReplier(
        interval_minutes=args.interval,
        headless=args.headless
    )

    if args.once:
        print("运行一次轮询...")
        replier.poll_and_reply()
        print("完成")
    else:
        print(f"启动自动回复轮询，间隔 {args.interval} 分钟...")
        print("按 Ctrl+C 停止")
        replier.start()
        try:
            while True:
                time.sleep(60)
        except KeyboardInterrupt:
            print("\n正在停止...")
            replier.stop()
            print("已停止")
