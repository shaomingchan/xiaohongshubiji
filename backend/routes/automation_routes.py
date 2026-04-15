"""
自动化模块路由（自动发布、自动回复）
"""
import os
import json
import logging
from flask import Blueprint, request, jsonify
from pathlib import Path
from typing import Dict, Any

from backend.services.history import HistoryService

logger = logging.getLogger(__name__)

automation_bp = Blueprint('automation', __name__, url_prefix='/api/automation')

# 全局保存 replier 实例（单例）
_replier_instance = None


@automation_bp.route('/status', methods=['GET'])
def get_status():
    """获取自动化状态"""
    try:
        from automation.replier import CommentReplier

        # 检查 Cookie 是否存在
        cookie_path = Path("automation/cookies.json")
        has_cookie = cookie_path.exists()

        # 获取回复器状态
        if _replier_instance:
            status = _replier_instance.get_status()
            status['has_cookie'] = has_cookie
        else:
            status = {
                'running': False,
                'replied_count': 0,
                'interval_minutes': 30,
                'has_cookie': has_cookie
            }

        return jsonify({
            'success': True,
            'data': status
        })
    except Exception as e:
        logger.error(f"获取状态失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@automation_bp.route('/login-check', methods=['GET'])
def check_login():
    """打开浏览器检查登录状态，如果未登录，等待用户手动登录"""
    try:
        from automation.publisher import XiaohongshuPublisher

        publisher = XiaohongshuPublisher(headless=False)
        publisher.start()

        if publisher.check_login_status():
            publisher.close()
            return jsonify({
                'success': True,
                'logged_in': True,
                'message': '已登录'
            })
        else:
            # 需要用户手动登录
            success = publisher.wait_for_login(timeout_minutes=10)
            publisher.close()
            if success:
                return jsonify({
                    'success': True,
                    'logged_in': True,
                    'message': '登录成功'
                })
            else:
                return jsonify({
                    'success': True,
                    'logged_in': False,
                    'message': '登录超时或失败'
                })
    except Exception as e:
        logger.error(f"登录检查失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@automation_bp.route('/publish', methods=['POST'])
def publish_note():
    """从历史记录发布笔记"""
    try:
        from automation.publisher import XiaohongshuPublisher

        data = request.get_json()
        record_id = data.get('record_id')

        if not record_id:
            return jsonify({
                'success': False,
                'error': '缺少 record_id'
            }), 400

        # 从历史记录加载内容和图片路径
        history_service = HistoryService()
        record = history_service.get_record(record_id)

        if not record:
            return jsonify({
                'success': False,
                'error': f'找不到记录 {record_id}'
            }), 404

        # 获取生成的图片路径
        image_dir = Path("history") / record_id / "output"
        image_paths = []
        if image_dir.exists():
            for i in range(len(record.get('pages', []))):
                img_path = image_dir / f"page_{i}.png"
                if img_path.exists():
                    image_paths.append(str(img_path))

        if not image_paths:
            return jsonify({
                'success': False,
                'error': '找不到生成的图片文件'
            }), 404

        # 获取标题、内容、标签
        titles = record.get('content', {}).get('titles', [])
        title = titles[0] if titles else ""
        content = record.get('content', {}).get('copywriting', "")
        tags = record.get('content', {}).get('tags', [])

        logger.info(f"开始发布笔记: {title}，{len(image_paths)} 张图片")

        # 发布
        publisher = XiaohongshuPublisher(headless=False)
        success, message = publisher.publish_note(
            title=title,
            content=content,
            tags=tags,
            image_paths=image_paths
        )

        return jsonify({
            'success': success,
            'message': message
        })

    except Exception as e:
        logger.error(f"发布失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@automation_bp.route('/reply/start', methods=['POST'])
def start_reply():
    """启动自动回复"""
    global _replier_instance
    try:
        from automation.replier import CommentReplier
        data = request.get_json() or {}
        interval = data.get('interval', 30)

        cookie_path = Path("automation/cookies.json")
        if not cookie_path.exists():
            return jsonify({
                'success': False,
                'error': '请先完成登录，才能启动自动回复'
            }), 400

        if _replier_instance and _replier_instance.running:
            return jsonify({
                'success': False,
                'error': '自动回复已经在运行中'
            }), 400

        _replier_instance = CommentReplier(
            interval_minutes=interval,
            headless=True
        )
        success = _replier_instance.start()

        if success:
            return jsonify({
                'success': True,
                'message': f'自动回复已启动，轮询间隔 {interval} 分钟'
            })
        else:
            return jsonify({
                'success': False,
                'error': '启动失败'
            }), 500

    except Exception as e:
        logger.error(f"启动自动回复失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@automation_bp.route('/reply/stop', methods=['POST'])
def stop_reply():
    """停止自动回复"""
    global _replier_instance
    try:
        if not _replier_instance or not _replier_instance.running:
            return jsonify({
                'success': False,
                'error': '自动回复没有在运行'
            }), 400

        _replier_instance.stop()
        return jsonify({
            'success': True,
            'message': '自动回复已停止'
        })

    except Exception as e:
        logger.error(f"停止自动回复失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@automation_bp.route('/reply/logs', methods=['GET'])
def get_reply_logs():
    """获取回复日志（简化实现，记录已回复数量）"""
    global _replier_instance
    try:
        if _replier_instance:
            status = _replier_instance.get_status()
            return jsonify({
                'success': True,
                'data': {
                    'replied_count': status.get('replied_count', 0),
                    'running': status.get('running', False)
                }
            })
        else:
            return jsonify({
                'success': True,
                'data': {
                    'replied_count': 0,
                    'running': False
                }
            })
    except Exception as e:
        logger.error(f"获取日志失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
