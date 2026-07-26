import datetime

from langchain_openai import ChatOpenAI

from market_analyst import create_market_analyst, create_multi_stocks_market_analyst_ak
from tradingagents.agents.utils.agent_utils import Toolkit

if __name__ == '__main__':
    llm = ChatOpenAI(
        model="deepseek-chat",  # 你要用的 DeepSeek 模型
        api_key="sk-88658b1575c14130ad1dfde6f12ef2fb",  # 直接写死 key
        base_url="https://api.deepseek.com/v1"  # DeepSeek API 地址
    )
    toolkit = Toolkit()
    market_node = create_multi_stocks_market_analyst_ak(llm, toolkit)

    state = {
        "trade_date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "company_of_interest": ["000001","600519"],  # 茅台股票代码示例
        "messages": [],
    }

    result = market_node(state)
    print("=== 返回结果 ===")
    print(result["market_report"])