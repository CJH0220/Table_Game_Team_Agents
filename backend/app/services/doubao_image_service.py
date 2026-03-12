import os
from typing import Optional

from openai import OpenAI


class DoubaoImageService:
    """
    豆包/火山引擎文生图通常提供 OpenAI 兼容接口。
    这里用 openai SDK 以 base_url + api_key 的方式调用。
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
    ):
        self.api_key = api_key or os.getenv("DOUBAO_API_KEY", "")
        self.base_url = base_url or os.getenv("DOUBAO_BASE_URL", "").rstrip("/")
        self.model = model or os.getenv("DOUBAO_IMAGE_MODEL", "")

        if not self.api_key or not self.base_url or not self.model:
            raise RuntimeError(
                "Doubao image config missing. Please set DOUBAO_API_KEY / DOUBAO_BASE_URL / DOUBAO_IMAGE_MODEL in .env"
            )

        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)

    def generate_image_url(self, prompt: str, size: str = "1024x1024") -> str:
        resp = self.client.images.generate(
            model=self.model,
            prompt=prompt,
            size=size,
            response_format="url",
        )
        # OpenAI compatible: resp.data[0].url
        return resp.data[0].url
