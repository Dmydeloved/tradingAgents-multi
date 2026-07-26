import datetime

from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI

from tradingagents.agents.analysts.fundamentals_analyst import create_multi_fundamentals_analyst
from tradingagents.agents.analysts.market_analyst import create_multi_stocks_market_analyst
from tradingagents.agents.utils.agent_utils import Toolkit
from webServer.agentAnalyst.coordinator_agent import CoordinatorAgent, MultiCoordinatorAgent
from webServer.agentAnalyst.fundamental_agent_analyst import FundamentalAnalyst
from webServer.agentAnalyst.market_agent_analyst import MarketAnalyst
from webServer.agentAnalyst.news_agent_analyst import NewsAnalyst
from webServer.agentAnalyst.social_media_agent_analyst import SocialMediaAnalyst

if __name__ == "__main__":
    llm = ChatOpenAI(
        model="deepseek-chat",  # DeepSeek 模型
        api_key="sk-88658b1575c14130ad1dfde6f12ef2fb",  # 测试用 key
        base_url="https://api.deepseek.com/v1",
    )
    toolkit = Toolkit()
    market_agent = MarketAnalyst(llm,toolkit)
    fundamental_agent = FundamentalAnalyst(llm,toolkit)
    news_agent = NewsAnalyst(llm,toolkit)
    social_media_agent = SocialMediaAnalyst(llm,toolkit)
    coordinator_agent = CoordinatorAgent(llm, toolkit)
    # 初始化 state
    state = {
        "trade_date": "2025-09-19",
        "company_of_interest": "000001",
        "messages": [
            {"role": "user", "content": "请对平安银行做一个全面分析，并给出投资建议。"}
        ]
    }
    result = market_agent.run(state)
    print("==================================")
    print(type(result))
    print(result)
    # test_node = create_multi_stocks_market_analyst(llm,toolkit)
    # test_fundamentals_node = create_multi_fundamentals_analyst(llm,toolkit)


    # test_multi_coordinator = MultiCoordinatorAgent(llm,toolkit)
    # state = {
    #     "trade_date": "2025-10-25",
    #     "company_list": ["AAPL", "MSFT", "NVDA"],
    #     "messages": []
    # }
    #
    # result = test_multi_coordinator.run(f"{state}")
    # print("=======================")
    # print(result)