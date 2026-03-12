
from hello_agents import HelloAgentsLLM
import os
from dotenv import load_dotenv

# 加载同目录下的 .env（避免写死本机绝对路径）
_ENV_PATH = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(_ENV_PATH)

# 创建 LLM
llm = HelloAgentsLLM()
