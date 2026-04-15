"""
选题助手相关 API 路由

包含功能：
- 生成选题建议
"""

import time
import logging
from flask import Blueprint, request, jsonify
from backend.services.topic_assistant import get_topic_assistant_service
from .utils import log_request, log_error

logger = logging.getLogger(__name__)


def create_topic_blueprint():
    """创建选题助手路由蓝图（工厂函数，支持多次调用）"""
    topic_bp = Blueprint('topic', __name__)

    @topic_bp.route('/topics/generate', methods=['POST'])
    def generate_topics():
        """
        生成选题建议

        请求格式（application/json）：
        - field: 内容领域（可选）
        - audience: 目标人群（可选）
        - description: 自由描述（可选）
        - style: 选题风格 - "conservative"（保守稳健）或 "creative"（大胆创新），默认 "balanced"

        返回：
        - success: 是否成功
        - topics: 选题列表
        """
        start_time = time.time()

        try:
            data = request.get_json()
            field = data.get('field', '').strip()
            audience = data.get('audience', '').strip()
            description = data.get('description', '').strip()
            style = data.get('style', 'balanced')

            log_request('/topics/generate', {
                'field': field,
                'audience': audience,
                'description': description[:50] if description else '',
                'style': style
            })

            # 验证至少有一个输入
            if not field and not audience and not description:
                logger.warning("选题生成请求缺少输入参数")
                return jsonify({
                    "success": False,
                    "error": "参数错误：请至少填写一项（内容领域、目标人群或详细描述）"
                }), 400

            # 验证风格参数
            if style not in ['conservative', 'creative', 'balanced']:
                logger.warning(f"无效的风格参数: {style}")
                style = 'balanced'

            # 调用选题生成服务
            logger.info(f"🔄 开始生成选题，风格: {style}")
            topic_service = get_topic_assistant_service()
            result = topic_service.generate_topics(
                field=field,
                audience=audience,
                description=description,
                style=style
            )

            # 记录结果
            elapsed = time.time() - start_time
            if result["success"]:
                logger.info(f"✅ 选题生成成功，耗时 {elapsed:.2f}s，共 {len(result.get('topics', []))} 个选题")
                return jsonify(result), 200
            else:
                logger.error(f"❌ 选题生成失败: {result.get('error', '未知错误')}")
                return jsonify(result), 500

        except Exception as e:
            log_error('/topics/generate', e)
            error_msg = str(e)
            return jsonify({
                "success": False,
                "error": f"选题生成异常。\n错误详情: {error_msg}\n建议：检查后端日志获取更多信息"
            }), 500

    return topic_bp
