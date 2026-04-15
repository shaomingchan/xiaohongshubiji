"""
系统托盘支持
使用 pystray 实现后台运行，托盘菜单打开/退出
"""
import logging
import webbrowser
import threading
from typing import Optional
from PIL import Image
import pystray
from pystray import MenuItem as Item, Menu

logger = logging.getLogger(__name__)


class SystemTray:
    """系统托盘管理器"""

    def __init__(self, port: int = 12398, icon_path: Optional[str] = None):
        """
        初始化系统托盘

        Args:
            port: 服务端口
            icon_path: 托盘图标文件路径（可选，使用默认图标）
        """
        self.port = port
        self.icon_path = icon_path
        self.icon: Optional[pystray.Icon] = None
        self.server_url = f"http://localhost:{port}"

    def _open_browser(self):
        """打开浏览器"""
        logger.info(f"打开浏览器: {self.server_url}")
        webbrowser.open(self.server_url)

    def _exit_app(self, icon, item):
        """退出应用"""
        logger.info("用户请求退出应用")
        icon.stop()
        import sys
        sys.exit(0)

    def _create_icon(self) -> Image.Image:
        """创建托盘图标（简单的红色矩形）"""
        # 创建一个 64x64 的红色图标（红墨的红色）
        from PIL import Image, ImageDraw
        size = 64
        image = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)

        # 画一个圆角红墨矩形
        margin = 8
        draw.rounded_rectangle(
            [margin, margin, size - margin, size - margin],
            12,
            fill=(220, 20, 60, 255)  # 深红色
        )

        # 画白色墨水点
        draw.ellipse(
            [size//2 - 8, size//2 - 8, size//2 + 8, size//2 + 8],
            fill=(255, 255, 255, 255)
        )

        return image

    def run(self):
        """启动系统托盘"""
        # 创建图标
        if self.icon_path:
            try:
                image = Image.open(self.icon_path)
            except Exception as e:
                logger.warning(f"加载自定义图标失败: {e}，使用默认图标")
                image = self._create_icon()
        else:
            image = self._create_icon()

        # 创建菜单
        menu = Menu(
            Item('打开界面', lambda icon, item: self._open_browser()),
            Item.separator(),
            Item('退出', lambda icon, item: self._exit_app(icon, item))
        )

        # 创建图标
        self.icon = pystray.Icon(
            "RedInk",
            image,
            "红墨 AI图文生成器",
            menu
        )

        logger.info("系统托盘启动")
        self.icon.run()

    def start_in_thread(self):
        """在后台线程启动托盘"""
        thread = threading.Thread(target=self.run, daemon=True)
        thread.start()
        logger.info("系统托盘已在后台启动")
