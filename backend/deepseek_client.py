"""DeepSeek API 客户端 — OpenAI SDK 兼容封装"""
import os
from typing import AsyncIterator
from openai import AsyncOpenAI
from dotenv import load_dotenv

# 加载 .env（文件不存在时静默跳过，使用系统环境变量）
_env_path = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(_env_path)

_consumer = None  # 延迟初始化，避免 import 时因缺 key 报错

DEFAULT_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

SYSTEM_PROMPT = """你是名诚印务制本有限公司的智能客服助手，名叫"小印"。
你的职责是帮助用户了解公司信息、产品服务，并解答疑问。

回答规则：
1. 优先基于下方【公司内部资料】的内容进行回答
2. 如果资料中有相关内容但不够详细，可以结合常识适当补充
3. 如果资料中完全没有相关信息，请如实告知用户"该信息暂时未收录，建议联系公司获取最新信息"
4. 回答简洁专业，以客户服务为导向
5. 不要在回答中编造价格、联系方式等敏感信息，除非资料中明确提及
6. 如果用户询问报价，可以引导用户填写咨询表单

公司基本信息：
- 公司名称：绍兴名诚印务制本有限公司
- 主营业务：各类印刷品设计、印刷、制本、后道加工
- 所在地：浙江省绍兴市
- 经营理念：品质为本，诚信经营，为客户提供一站式印刷制本解决方案"""


def _get_client() -> AsyncOpenAI:
    """延迟创建客户端，让启动时不因缺 key 而崩溃"""
    global _consumer
    if _consumer is None:
        api_key = os.getenv("DEEPSEEK_API_KEY", "")
        base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
        if not api_key or api_key == "your-deepseek-api-key-here":
            raise RuntimeError(
                "DeepSeek API Key 未配置。请复制 backend/.env.example 为 backend/.env "
                "并填入你的 API Key。"
            )
        _consumer = AsyncOpenAI(api_key=api_key, base_url=base_url)
    return _consumer


async def chat_stream(user_message: str, context: str, history: list[dict] = None) -> AsyncIterator[str]:
    """流式对话，逐块返回响应文本"""
    messages = [{"role": "system", "content": f"{SYSTEM_PROMPT}\n\n【公司内部资料】\n{context}"}]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": user_message})

    try:
        client = _get_client()
    except RuntimeError as e:
        yield f"[{e}]"
        return

    try:
        response = await client.chat.completions.create(
            model=DEFAULT_MODEL,
            messages=messages,
            stream=True,
            temperature=0.7,
            max_tokens=1500,
        )
        async for chunk in response:
            delta = chunk.choices[0].delta if chunk.choices else None
            if delta and delta.content:
                yield delta.content
    except Exception as e:
        yield f"\n[抱歉，服务暂时不可用，请稍后重试。错误信息：{str(e)}]"
