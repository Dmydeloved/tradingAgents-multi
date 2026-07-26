from typing import Dict, Any, Annotated, List

from langchain_openai import ChatOpenAI
from langgraph.prebuilt import ToolNode
from langgraph.graph import END, StateGraph, START
from langgraph.graph.message import MessagesState  # 用于消息状态管理
from copy import deepcopy

from fundamentals_analyst import create_fundamentals_analyst, create_multi_fundamentals_analyst
from tradingagents.agents.utils.agent_utils import Toolkit, create_msg_delete


# -------------------
# AgentState 定义
# -------------------
class AgentState(MessagesState):
    """自定义 Agent 状态，继承自 MessagesState，确保和 langgraph 兼容"""

    company_of_interest: Annotated[List[str], "目标公司代码或名称列表"]
    trade_date: Annotated[str, "交易日期"]

    investment_debate_state: Annotated[str, "投资讨论状态"]
    risk_debate_state: Annotated[str, "风险讨论状态"]

    market_report: Annotated[str, "市场分析报告"]
    fundamentals_report: Annotated[str, "基本面分析报告"]
    sentiment_report: Annotated[str, "情绪分析报告"]
    news_report: Annotated[str, "新闻报告"]


# -------------------
# 控制逻辑
# -------------------
def should_continue_fundamentals(state: AgentState):
    """Determine if fundamentals analysis should continue."""
    messages = state["messages"]
    if not messages:
        return END

    last_message = messages[-1]

    # 只有 AIMessage 才有 tool_calls 属性
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools_fundamentals"
    return END


def create_initial_state(company_list: List[str], trade_date: str) -> Dict[str, Any]:
    """
    创建初始状态，支持多只股票。

    Args:
        company_list: 股票代码或名称列表
        trade_date: 交易日期
    """
    return {
        "messages": [("human", f"分析股票列表: {', '.join(company_list)}")],  # ✅ 人类消息展示股票集合
        "company_of_interest": company_list,  # ✅ 改为列表
        "trade_date": str(trade_date),
        "investment_debate_state": "",
        "risk_debate_state": "",
        "market_report": "",
        "fundamentals_report": "",
        "sentiment_report": "",
        "news_report": "",
    }

# -------------------
# 主程序
# -------------------
if __name__ == "__main__":
    llm = ChatOpenAI(
        model="deepseek-chat",  # DeepSeek 模型
        api_key="sk-88658b1575c14130ad1dfde6f12ef2fb",  # 测试用 key
        base_url="https://api.deepseek.com/v1",
    )
    toolkit = Toolkit()

    fundamental_node = create_multi_fundamentals_analyst(llm, toolkit)
    delete_nodes = create_msg_delete()

    # 构建 ToolNode，注册你需要的工具
    tool_node = ToolNode(
        [
            toolkit.get_stock_fundamentals_unified,
            toolkit.get_finnhub_company_insider_sentiment,
            toolkit.get_finnhub_company_insider_transactions,
            toolkit.get_simfin_balance_sheet,
            toolkit.get_simfin_cashflow,
            toolkit.get_simfin_income_stmt,
        ]
    )

    # 初始化 state
    state = {
        "trade_date": "2025-10-25",
        "company_of_interest": ["AAPL", "MSFT", "NVDA"],
        "messages": []
    }

    workflow = StateGraph(AgentState)

    # 添加节点
    workflow.add_node("Fundamentals Analyst", fundamental_node)
    workflow.add_node("Msg Clear Fundamental", delete_nodes)
    workflow.add_node("tools_fundamentals", tool_node)

    workflow.add_edge(START, "Fundamentals Analyst")

    # Add conditional edges for current analyst
    workflow.add_conditional_edges(
        "Fundamentals Analyst",
        should_continue_fundamentals,
        ["tools_fundamentals", END],
    )
    workflow.add_edge("tools_fundamentals", "Fundamentals Analyst")

    init_agent_state = create_initial_state(
        state["company_of_interest"], state["trade_date"]
    )

    args = {
        "stream_mode": "values",
        "config": {"recursion_limit": 100},
    }

    final_result = workflow.compile().invoke(init_agent_state, **args)
    print(final_result)
    print("="*50)
    print(final_result.get("fundamentals_report",""))


