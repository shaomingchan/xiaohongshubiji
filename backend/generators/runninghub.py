"""RunningHub ComfyUI 工作流图片生成器"""
import logging
import time
import requests
import base64
from typing import Dict, Any, Optional
from .base import ImageGeneratorBase

logger = logging.getLogger(__name__)


class RunningHubGenerator(ImageGeneratorBase):
    """RunningHub ComfyUI 工作流图片生成器"""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.api_key = config.get('api_key')
        self.base_url = (config.get('base_url') or 'https://www.runninghub.cn').rstrip('/')
        self.workflow_id = config.get('workflow_id', '2039936535147057153')  # 默认工作流 ID
        self.model = config.get('model', 'comfyui-workflow')

        # API 端点
        self.run_endpoint = f"{self.base_url}/openapi/v2/run/ai-app/{self.workflow_id}"
        self.query_endpoint = f"{self.base_url}/openapi/v2/query"
        self.upload_endpoint = f"{self.base_url}/openapi/v2/media/upload/binary"

        # 默认参数
        self.aspect_ratio = config.get('aspect_ratio', '9:16')
        self.resolution = config.get('resolution', '2k')
        self.instance_type = config.get('instance_type', 'default')

        logger.info(f"RunningHub 生成器初始化: workflow_id={self.workflow_id}")

    def validate_config(self) -> bool:
        """验证配置"""
        if not self.api_key:
            raise ValueError("RunningHub API Key 未配置")
        return True

    def _upload_image(self, image_data: bytes) -> str:
        """
        上传图片到 RunningHub

        Args:
            image_data: 图片二进制数据

        Returns:
            上传后的文件名
        """
        headers = {
            'Authorization': f'Bearer {self.api_key}'
        }

        files = {
            'file': ('image.png', image_data, 'image/png')
        }

        try:
            response = requests.post(
                self.upload_endpoint,
                headers=headers,
                files=files,
                timeout=60
            )

            if response.status_code != 200:
                raise Exception(f"图片上传失败: {response.text}")

            result = response.json()
            if result.get('code') != 0:
                raise Exception(f"图片上传失败: {result.get('message')}")

            # 返回文件名
            file_name = result['data']['fileName']
            logger.debug(f"图片上传成功: {file_name}")
            return file_name

        except Exception as e:
            logger.error(f"图片上传异常: {e}")
            raise

    def _submit_task(self, prompt: str, reference_images: list = None) -> str:
        """
        提交生成任务

        Args:
            prompt: 提示词
            reference_images: 参考图片列表（可选）

        Returns:
            任务 ID
        """
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}'
        }

        # 构建节点参数列表
        node_info_list = [
            {
                "nodeId": "1",
                "fieldName": "aspectRatio",
                "fieldValue": self.aspect_ratio,
                "description": "aspectRatio"
            },
            {
                "nodeId": "1",
                "fieldName": "resolution",
                "fieldValue": self.resolution,
                "description": "resolution"
            },
            {
                "nodeId": "9",
                "fieldName": "text",
                "fieldValue": prompt,
                "description": "text"
            }
        ]

        # 如果有参考图片，添加到节点参数中
        if reference_images:
            for idx, img_filename in enumerate(reference_images[:3], start=2):
                node_info_list.append({
                    "nodeId": str(idx),
                    "fieldName": "image",
                    "fieldValue": img_filename,
                    "description": f"image{idx-1}"
                })

        payload = {
            "nodeInfoList": node_info_list,
            "instanceType": self.instance_type,
            "usePersonalQueue": "false"
        }

        try:
            response = requests.post(
                self.run_endpoint,
                json=payload,
                headers=headers,
                timeout=60
            )

            if response.status_code != 200:
                raise Exception(f"任务提交失败 (HTTP {response.status_code}): {response.text}")

            result = response.json()
            task_id = result.get('taskId')

            if not task_id:
                raise Exception(f"任务提交失败: 未返回 taskId - {result}")

            logger.info(f"任务提交成功: taskId={task_id}, status={result.get('status')}")
            return task_id

        except Exception as e:
            logger.error(f"任务提交异常: {e}")
            raise

    def _query_task(self, task_id: str, max_wait: int = 300) -> Dict[str, Any]:
        """
        查询任务结果（轮询直到完成）

        Args:
            task_id: 任务 ID
            max_wait: 最大等待时间（秒）

        Returns:
            任务结果
        """
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}'
        }

        payload = {
            "taskId": task_id
        }

        start_time = time.time()

        while True:
            try:
                response = requests.post(
                    self.query_endpoint,
                    json=payload,
                    headers=headers,
                    timeout=30
                )

                if response.status_code != 200:
                    raise Exception(f"任务查询失败: {response.text}")

                result = response.json()
                status = result.get('status')

                logger.debug(f"任务状态: {status}")

                if status == 'SUCCESS':
                    logger.info(f"任务完成: taskId={task_id}")
                    return result
                elif status == 'FAILED':
                    error_msg = result.get('errorMessage', '未知错误')
                    raise Exception(f"任务失败: {error_msg}")
                elif status in ['QUEUED', 'RUNNING']:
                    # 检查是否超时
                    elapsed = time.time() - start_time
                    if elapsed > max_wait:
                        raise Exception(f"任务超时（{max_wait}秒）")

                    # 等待后重试
                    time.sleep(5)
                else:
                    raise Exception(f"未知任务状态: {status}")

            except Exception as e:
                logger.error(f"任务查询异常: {e}")
                raise

    def _download_image(self, url: str) -> bytes:
        """
        下载生成的图片

        Args:
            url: 图片 URL

        Returns:
            图片二进制数据
        """
        try:
            response = requests.get(url, timeout=60)

            if response.status_code != 200:
                raise Exception(f"图片下载失败: HTTP {response.status_code}")

            logger.debug(f"图片下载成功: {len(response.content)} bytes")
            return response.content

        except Exception as e:
            logger.error(f"图片下载异常: {e}")
            raise

    def generate_image(
        self,
        prompt: str,
        reference_images: list = None,
        **kwargs
    ) -> bytes:
        """
        生成图片

        Args:
            prompt: 提示词
            reference_images: 参考图片列表（bytes 格式）
            **kwargs: 其他参数

        Returns:
            图片二进制数据
        """
        try:
            logger.info(f"开始生成图片: prompt={prompt[:100]}...")

            # 如果有参考图片，先上传
            uploaded_filenames = []
            if reference_images:
                logger.info(f"上传 {len(reference_images)} 张参考图片...")
                for img_data in reference_images:
                    filename = self._upload_image(img_data)
                    uploaded_filenames.append(filename)

            # 提交任务
            task_id = self._submit_task(prompt, uploaded_filenames)

            # 轮询任务结果
            result = self._query_task(task_id)

            # 提取图片 URL
            results = result.get('results', [])
            if not results:
                raise Exception("任务完成但未返回结果")

            # 获取第一个结果的 URL
            image_url = results[0].get('url')
            if not image_url:
                raise Exception("结果中未找到图片 URL")

            logger.info(f"图片生成成功，开始下载: {image_url}")

            # 下载图片
            image_data = self._download_image(image_url)

            return image_data

        except Exception as e:
            error_msg = str(e)
            logger.error(f"图片生成失败: {error_msg}")

            # 提供更友好的错误信息
            if "401" in error_msg or "unauthorized" in error_msg.lower():
                raise Exception(
                    "❌ RunningHub API Key 认证失败\n\n"
                    "【解决方案】\n"
                    "1. 检查 API Key 是否正确\n"
                    "2. 确认账户余额充足\n"
                    "3. 检查是否有会员权限"
                )
            elif "timeout" in error_msg.lower() or "超时" in error_msg:
                raise Exception(
                    "⏳ 图片生成超时\n\n"
                    "【说明】\n"
                    "ComfyUI 工作流执行时间较长。\n\n"
                    "【解决方案】\n"
                    "1. 稍后重试\n"
                    "2. 简化提示词\n"
                    "3. 检查工作流配置"
                )
            else:
                raise Exception(f"RunningHub 图片生成失败: {error_msg}")
