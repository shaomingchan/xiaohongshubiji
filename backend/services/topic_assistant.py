"""
选题助手服务

帮助用户生成小红书爆款选题建议
"""

import json
import logging
import re
from pathlib import Path
from typing import Dict, List, Any
import yaml
from backend.utils.text_client import get_text_chat_client

logger = logging.getLogger(__name__)


class TopicAssistantService:
    """选题助手服务：生成爆款选题建议"""

    def __init__(self):
        logger.debug("初始化 TopicAssistantService...")
        self.text_config = self._load_text_config()
        self.client = self._get_client()
        logger.info(f"TopicAssistantService 初始化完成，使用服务商: {self.text_config.get('active_provider')}")

    def _load_text_config(self) -> dict:
        """加载文本生成配置"""
        config_path = Path(__file__).parent.parent.parent / 'text_providers.yaml'
        logger.debug(f"加载文本配置: {config_path}")

        if config_path.exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f) or {}
                logger.debug(f"文本配置加载成功: active={config.get('active_provider')}")
                return config
            except yaml.YAMLError as e:
                logger.error(f"文本配置 YAML 解析失败: {e}")
                raise ValueError(
                    f"文本配置文件格式错误: text_providers.yaml\n"
                    f"YAML 解析错误: {e}\n"
                    "解决方案：检查 YAML 缩进和语法"
                )

        logger.warning("text_providers.yaml 不存在，使用默认配置")
        return {
            'active_provider': 'google_gemini',
            'providers': {
                'google_gemini': {
                    'type': 'google_gemini',
                    'model': 'gemini-2.0-flash-exp',
                    'temperature': 1.0,
                    'max_output_tokens': 8000
                }
            }
        }

    def _get_client(self):
        """根据配置获取客户端"""
        active_provider = self.text_config.get('active_provider', 'google_gemini')
        providers = self.text_config.get('providers', {})

        if not providers:
            logger.error("未找到任何文本生成服务商配置")
            raise ValueError(
                "未找到任何文本生成服务商配置。\n"
                "解决方案：\n"
                "1. 在系统设置页面添加文本生成服务商\n"
                "2. 或手动编辑 text_providers.yaml 文件"
            )

        if active_provider not in providers:
            available = ', '.join(providers.keys())
            logger.error(f"文本服务商 [{active_provider}] 不存在，可用: {available}")
            raise ValueError(
                f"未找到文本生成服务商配置: {active_provider}\n"
                f"可用的服务商: {available}\n"
                "解决方案：在系统设置中选择一个可用的服务商"
            )

        provider_config = providers.get(active_provider, {})

        if not provider_config.get('api_key'):
            logger.error(f"文本服务商 [{active_provider}] 未配置 API Key")
            raise ValueError(
                f"文本服务商 {active_provider} 未配置 API Key\n"
                "解决方案：在系统设置页面编辑该服务商，填写 API Key"
            )

        logger.info(f"使用文本服务商: {active_provider} (type={provider_config.get('type')})")
        return get_text_chat_client(provider_config)

    def _parse_json_response(self, response_text: str) -> Dict[str, Any]:
        """解析 AI 返回的 JSON 响应"""
        # 尝试直接解析
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            pass

        # 尝试从 markdown 代码块中提取
        json_match = re.search(r'```(?:json)?\s*\n?([\s\S]*?)\n?```', response_text)
        if json_match:
            try:
                return json.loads(json_match.group(1).strip())
            except json.JSONDecodeError:
                pass

        # 尝试找到 JSON 对象的开始和结束
        start_idx = response_text.find('{')
        end_idx = response_text.rfind('}')
        if start_idx != -1 and end_idx != -1:
            try:
                return json.loads(response_text[start_idx:end_idx + 1])
            except json.JSONDecodeError:
                pass

        logger.error(f"无法解析 JSON 响应: {response_text[:200]}...")
        raise ValueError("AI 返回的内容格式不正确，无法解析")

    def generate_topics(
        self,
        field: str = "",
        audience: str = "",
        description: str = "",
        style: str = "balanced"
    ) -> Dict[str, Any]:
        """
        生成选题建议

        参数：
            field: 内容领域（可选）
            audience: 目标人群（可选）
            description: 自由描述（可选）
            style: 选题风格 - "conservative"（保守稳健）或 "creative"（大胆创新）

        返回：
            包含 topics 列表的字典
        """
        try:
            logger.info(f"开始生成选题: field={field}, audience={audience}, style={style}")

            # 构建用户输入描述
            user_input_parts = []
            if field:
                user_input_parts.append(f"内容领域：{field}")
            if audience:
                user_input_parts.append(f"目标人群：{audience}")
            if description:
                user_input_parts.append(f"详细描述：{description}")

            user_input = "\n".join(user_input_parts) if user_input_parts else "通用内容创作"

            # 根据风格调整提示词
            if style == "conservative":
                style_instruction = """
选题风格要求：保守稳健
- 选择经过验证的热门话题
- 避免过于小众或冒险的选题
- 注重实用性和普适性
- 适合新手创作者
"""
            else:  # creative
                style_instruction = """
选题风格要求：大胆创新
- 寻找差异化角度和新颖切入点
- 可以尝试小众但有潜力的话题
- 注重创意和独特性
- 适合有经验的创作者
"""

            # 构建提示词
            prompt = f"""你是小红书顶级选题策划专家，擅长挖掘10万+爆款选题。

用户需求：
{user_input}

{style_instruction}

## 任务要求

请生成 10 个高质量的小红书选题建议，每个选题必须包含：

1. **title**（标题）：
   - ≤20字，符合小红书爆款公式
   - 必须使用至少2个爆款技巧：数字法、疑问法、痛点法、利益法、反差法、紧迫法
   - 植入热搜词（如：平价、学生党、避坑、新手、必看）
   - 带1-2个emoji增强吸引力

2. **hook_type**（钩子类型）：
   - 说明使用了哪些爆款技巧
   - 例如："痛点+数字+利益"、"疑问+反差"

3. **target_audience**（目标人群）：
   - 精准描述目标用户画像
   - 例如："熬夜加班的年轻白领"、"预算有限的大学生"

4. **traffic_potential**（流量潜力）：
   - 评估：高、中高、中、中低、低
   - 基于话题热度、搜索量、竞争程度综合判断

5. **difficulty**（创作难度）：
   - 评估：易、中、难
   - 考虑内容准备、拍摄难度、专业门槛

6. **reason**（推荐理由）：
   - 50-100字，说明为什么这个选题有爆款潜力
   - 分析痛点、需求、市场空白等

## 输出格式

严格按以下 JSON 格式输出（必须是有效的 JSON，不要包含其他说明文字）：

```json
{{
  "topics": [
    {{
      "title": "熬夜党必看💡3招救回烂脸，亲测有效！",
      "hook_type": "痛点+数字+利益",
      "target_audience": "经常熬夜加班的年轻白领",
      "traffic_potential": "高",
      "difficulty": "易",
      "reason": "熬夜是现代年轻人的普遍痛点，皮肤问题是直接后果。'3招'给出明确解决方案，'亲测有效'增强可信度。此类实用型内容转化率高，容易引发共鸣和收藏。"
    }}
  ]
}}
```

## 注意事项
- 选题要有差异化，避免10个选题过于相似
- 标题要具体，避免"分享我的XXX心得"这种泛泛而谈
- 每个选题都要有明确的价值点，能解决用户的实际问题
- 考虑小红书用户特征：年轻、女性为主、注重颜值和生活品质

现在请生成 10 个选题建议：
"""

            # 从配置中获取模型参数
            active_provider = self.text_config.get('active_provider', 'google_gemini')
            providers = self.text_config.get('providers', {})
            provider_config = providers.get(active_provider, {})

            model = provider_config.get('model', 'gemini-2.0-flash-exp')
            temperature = provider_config.get('temperature', 1.0)
            max_output_tokens = provider_config.get('max_output_tokens', 4000)

            logger.info(f"调用文本生成 API: model={model}, temperature={temperature}")
            response_text = self.client.generate_text(
                prompt=prompt,
                model=model,
                temperature=temperature,
                max_output_tokens=max_output_tokens
            )

            logger.debug(f"API 返回文本长度: {len(response_text)} 字符")

            # 解析 JSON 响应
            result_data = self._parse_json_response(response_text)

            # 验证必要字段
            topics = result_data.get('topics', [])

            if not topics:
                raise ValueError("AI 返回的选题列表为空")

            logger.info(f"选题生成完成: {len(topics)} 个选题")

            return {
                "success": True,
                "topics": topics
            }

        except Exception as e:
            error_msg = str(e)
            logger.error(f"选题生成失败: {error_msg}")

            # 根据错误类型提供更详细的错误信息
            if "api_key" in error_msg.lower() or "unauthorized" in error_msg.lower() or "401" in error_msg:
                detailed_error = (
                    f"API 认证失败。\n"
                    f"错误详情: {error_msg}\n"
                    "可能原因：API Key 无效或已过期\n"
                    "解决方案：在系统设置页面检查并更新 API Key"
                )
            elif "model" in error_msg.lower() or "404" in error_msg:
                detailed_error = (
                    f"模型访问失败。\n"
                    f"错误详情: {error_msg}\n"
                    "解决方案：在系统设置页面检查模型名称配置"
                )
            elif "timeout" in error_msg.lower() or "连接" in error_msg:
                detailed_error = (
                    f"网络连接失败。\n"
                    f"错误详情: {error_msg}\n"
                    "解决方案：检查网络连接，稍后重试"
                )
            elif "rate" in error_msg.lower() or "429" in error_msg or "quota" in error_msg.lower():
                detailed_error = (
                    f"API 配额限制。\n"
                    f"错误详情: {error_msg}\n"
                    "解决方案：等待配额重置，或升级 API 套餐"
                )
            else:
                detailed_error = (
                    f"选题生成失败。\n"
                    f"错误详情: {error_msg}\n"
                    "建议：检查配置文件 text_providers.yaml"
                )

            return {
                "success": False,
                "error": detailed_error
            }


def get_topic_assistant_service() -> TopicAssistantService:
    """
    获取选题助手服务实例
    每次调用都创建新实例以确保配置是最新的
    """
    return TopicAssistantService()
