import datetime
from langchain_openai import ChatOpenAI
from tradingagents.agents.utils.agent_utils import Toolkit
from webServer.agentAnalyst.coordinator_agent import MultiCoordinatorAgent
from webServer.tools.report_format_tools import get_report_template
from webServer.tools.time_task_tools import get_state

# --------------------------
# 1. 定义报告格式模板（保持原有结构）
# --------------------------
# PRE_MARKET_TEMPLATE = """
# 请生成【{date} 盘前分析报告】，格式严格遵循以下结构：
#
# 1. 核心摘要：
#    - 隔夜市场动态（美股/港股/国际大宗商品关键走势）
#    - 今日重点关注事件（政策发布/数据公布/行业新闻）
#    - 大盘情绪预判（高开/低开概率，资金流向预期）
#
# 2. 板块前瞻：
#    - 3个潜在领涨板块及逻辑（附催化剂）
#    - 2个需警惕风险板块及原因
#
# 3. 关键数据预告：
#    - 今日将公布的经济数据（如CPI/PPI/PMI，时间点）
#    - 重要会议/政策窗口（如央行发布会、行业峰会）
#
# 4. 操作建议：
#    - 开盘策略（仓位调整方向、集合竞价关注点）
#    - 重点跟踪个股（3-5只，标注逻辑）
# """


# --------------------------
# 4. 使用示例
# --------------------------
if __name__ == "__main__":
    llm = ChatOpenAI(
        model="deepseek-chat",  # DeepSeek 模型
        api_key="sk-88658b1575c14130ad1dfde6f12ef2fb",  # 测试用 key
        base_url="https://api.deepseek.com/v1",
    )
    toolkit = Toolkit()
    test_multi_coordinator = MultiCoordinatorAgent(llm,toolkit)
    # state = {
    #     "trade_date": "2025-10-25",
    #     "company_list": ["AAPL", "MSFT", "NVDA"],
    #     "messages": []
    # }
    state = get_state()
    print(state)
    report_form = get_report_template()

    prompt = f"""
    请根据以下信息生成分析报告：

    【背景数据（供工具调用时参考）】
    {state}

    【最终报告必须严格遵循的格式】
    {report_form}

    要求：
    1. 工具调用时可使用背景数据中的 trade_date（交易日）、company_list（关注公司）等信息。
    2. 最终输出的报告结构、模块必须完全匹配上述格式，不遗漏任何要求的板块。
    3. 报告内容需结合工具调用结果和背景数据（如重点分析 company_list 中的公司）。
    """

    result = test_multi_coordinator.run(prompt)
    print("=======================")
    print(result)