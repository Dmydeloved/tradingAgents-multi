"""
多股票市场分析师
支持同时分析多只股票的市场技术指标和趋势
基于market_analyst.py扩展而来
"""

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.agents import create_react_agent, AgentExecutor
from langchain import hub
import time
import json
import traceback
from typing import List, Dict, Any, Union

# 导入分析模块日志装饰器
from tradingagents.utils.tool_logging import log_analyst_module

# 导入统一日志系统
from tradingagents.utils.logging_init import get_logger
logger = get_logger("default")

# 导入Google工具调用处理器
from tradingagents.agents.utils.google_tool_handler import GoogleToolCallHandler

# 导入股票工具
from tradingagents.utils.stock_utils import StockUtils


def _get_company_name(ticker: str, market_info: dict) -> str:
    """
    根据股票代码获取公司名称

    Args:
        ticker: 股票代码
        market_info: 市场信息字典

    Returns:
        str: 公司名称
    """
    try:
        if market_info['is_china']:
            # 中国A股：使用统一接口获取股票信息
            from tradingagents.dataflows.interface import get_china_stock_info_unified
            stock_info = get_china_stock_info_unified(ticker)

            # 解析股票名称
            if "股票名称:" in stock_info:
                company_name = stock_info.split("股票名称:")[1].split("\n")[0].strip()
                logger.debug(f"📊 [DEBUG] 从统一接口获取中国股票名称: {ticker} -> {company_name}")
                return company_name
            else:
                logger.warning(f"⚠️ [DEBUG] 无法从统一接口解析股票名称: {ticker}")
                return f"股票代码{ticker}"

        elif market_info['is_hk']:
            # 港股：使用改进的港股工具
            try:
                from tradingagents.dataflows.improved_hk_utils import get_hk_company_name_improved
                company_name = get_hk_company_name_improved(ticker)
                logger.debug(f"📊 [DEBUG] 使用改进港股工具获取名称: {ticker} -> {company_name}")
                return company_name
            except Exception as e:
                logger.debug(f"📊 [DEBUG] 改进港股工具获取名称失败: {e}")
                # 降级方案：生成友好的默认名称
                clean_ticker = ticker.replace('.HK', '').replace('.hk', '')
                return f"港股{clean_ticker}"

        elif market_info['is_us']:
            # 美股：使用简单映射或返回代码
            us_stock_names = {
                'AAPL': '苹果公司',
                'TSLA': '特斯拉',
                'NVDA': '英伟达',
                'MSFT': '微软',
                'GOOGL': '谷歌',
                'AMZN': '亚马逊',
                'META': 'Meta',
                'NFLX': '奈飞'
            }

            company_name = us_stock_names.get(ticker.upper(), f"美股{ticker}")
            logger.debug(f"📊 [DEBUG] 美股名称映射: {ticker} -> {company_name}")
            return company_name

        else:
            return f"股票{ticker}"

    except Exception as e:
        logger.error(f"❌ [DEBUG] 获取公司名称失败: {e}")
        return f"股票{ticker}"


def _process_single_stock_data(ticker: str, toolkit, current_date: str) -> Dict[str, Any]:
    """
    处理单只股票的数据获取

    Args:
        ticker: 股票代码
        toolkit: 工具包
        current_date: 当前日期

    Returns:
        Dict: 包含股票信息和数据的字典
    """
    try:
        # 获取市场信息
        market_info = StockUtils.get_market_info(ticker)

        # 获取公司名称
        company_name = _get_company_name(ticker, market_info)

        # 根据股票类型获取数据
        if toolkit.config["online_tools"]:
            try:
                # 使用统一的市场数据工具
                stock_data = toolkit.get_stock_market_data_unified.invoke({
                    'symbol': ticker,
                    'start_date': '2025-05-28',
                    'end_date': current_date
                })

                logger.debug(f"📊 [DEBUG] 成功获取{ticker}数据，长度: {len(str(stock_data))}")

                return {
                    "ticker": ticker,
                    "company_name": company_name,
                    "market_info": market_info,
                    "data": stock_data,
                    "status": "success",
                    "error": None
                }

            except Exception as e:
                logger.error(f"❌ [DEBUG] 获取{ticker}数据失败: {e}")
                return {
                    "ticker": ticker,
                    "company_name": company_name,
                    "market_info": market_info,
                    "data": None,
                    "status": "error",
                    "error": str(e)
                }
        else:
            return {
                "ticker": ticker,
                "company_name": company_name,
                "market_info": market_info,
                "data": "离线模式，暂不支持数据获取",
                "status": "offline",
                "error": None
            }

    except Exception as e:
        logger.error(f"❌ [DEBUG] 处理{ticker}失败: {e}")
        return {
            "ticker": ticker,
            "company_name": f"股票{ticker}",
            "market_info": {"market_name": "未知", "currency_name": "未知", "currency_symbol": "?"},
            "data": None,
            "status": "error",
            "error": str(e)
        }


def create_multi_stocks_market_analyst(llm, toolkit):
    """
    创建多股票市场分析师节点

    Args:
        llm: 语言模型
        toolkit: 工具包

    Returns:
        function: 多股票市场分析师节点函数
    """

    @log_analyst_module("multi_stocks_market")
    def multi_stocks_market_analyst_node(state):
        """
        多股票市场分析师节点

        Args:
            state: 包含股票列表和其他信息的状态

        Returns:
            dict: 分析结果
        """
        logger.debug(f"📊 [DEBUG] ===== 多股票市场分析师节点开始 =====")

        current_date = state["trade_date"]

        # 支持多种输入格式
        stock_list = []
        if "companies_of_interest" in state:
            # 多股票列表
            stock_list = state["companies_of_interest"]
        elif "company_of_interest" in state:
            # 单股票，转换为列表
            stock_list = [state["company_of_interest"]]
        else:
            logger.error("❌ [DEBUG] 未找到股票代码信息")
            return {
                "messages": [("assistant", "错误：未找到股票代码信息")],
                "multi_stocks_market_report": "错误：未找到股票代码信息",
            }

        # 确保stock_list是列表格式
        if isinstance(stock_list, str):
            stock_list = [stock_list]
        elif not isinstance(stock_list, list):
            stock_list = list(stock_list) if stock_list else []

        logger.debug(f"📊 [DEBUG] 输入参数: stocks={stock_list}, date={current_date}")
        logger.debug(f"📊 [DEBUG] 股票数量: {len(stock_list)}")

        if not stock_list:
            logger.error("❌ [DEBUG] 股票列表为空")
            return {
                "messages": [("assistant", "错误：股票列表为空")],
                "multi_stocks_market_report": "错误：股票列表为空",
            }

        # 处理每只股票的数据
        stocks_data = []
        successful_stocks = []
        failed_stocks = []

        for ticker in stock_list:
            if not ticker or str(ticker).strip() == "":
                continue

            ticker = str(ticker).strip()
            logger.debug(f"📊 [DEBUG] 处理股票: {ticker}")

            stock_result = _process_single_stock_data(ticker, toolkit, current_date)
            stocks_data.append(stock_result)

            if stock_result["status"] == "success":
                successful_stocks.append(ticker)
            else:
                failed_stocks.append(ticker)

        logger.info(f"📊 [多股票市场分析师] 数据获取完成 - 成功: {len(successful_stocks)}, 失败: {len(failed_stocks)}")

        if not successful_stocks:
            error_msg = f"所有股票数据获取失败。失败股票: {failed_stocks}"
            logger.error(f"❌ [DEBUG] {error_msg}")
            return {
                "messages": [("assistant", error_msg)],
                "multi_stocks_market_report": error_msg,
            }

        # 构建分析提示词
        stocks_info_summary = []
        detailed_data_summary = []

        for stock_data in stocks_data:
            if stock_data["status"] == "success":
                stocks_info_summary.append(
                    f"- {stock_data['company_name']}（{stock_data['ticker']}）"
                    f"- {stock_data['market_info']['market_name']}"
                    f"- {stock_data['market_info']['currency_name']}"
                )

                detailed_data_summary.append(
                    f"\n### {stock_data['company_name']}（{stock_data['ticker']}）数据\n"
                    f"{stock_data['data']}\n"
                )

        # 构建完整的分析提示词
        system_message = f"""你是一位专业的股票技术分析师，专门进行多股票对比分析。

**本次分析的股票组合：**
{chr(10).join(stocks_info_summary)}

**分析要求：**
1. 对每只股票进行独立的技术分析
2. 进行股票间的对比分析
3. 识别相关性和分化趋势
4. 提供投资组合建议
5. 评估整体市场风险

**输出格式：**
## 📊 股票组合概览
- 分析股票数量：{len(successful_stocks)}
- 涉及市场：[根据实际情况填写]
- 分析日期：{current_date}

## 📈 各股票技术分析

### [对每只股票进行详细分析]

## 🔄 股票对比分析
### 相关性分析
### 强弱对比
### 风险分散效果

## 💼 投资组合建议
### 配置建议
### 风险提示
### 时机建议

## 📋 总结与展望

请基于以下真实数据进行分析：
{chr(10).join(detailed_data_summary)}

使用中文进行分析，确保所有分析都基于真实数据。"""

        # 构建LLM调用
        if GoogleToolCallHandler.is_google_model(llm):
            logger.info(f"📊 [多股票市场分析师] 检测到Google模型，使用直接分析模式")

            # 对于Google模型，直接进行分析而不使用工具调用
            try:
                prompt = ChatPromptTemplate.from_messages([
                    ("system", system_message),
                    ("human", "请开始多股票技术分析。")
                ])

                result = llm.invoke(prompt.format_messages())
                report = result.content

                logger.info(f"📊 [多股票市场分析师] Google模型分析完成，报告长度: {len(report)}")

                return {
                    "messages": [result],
                    "multi_stocks_market_report": report,
                    "stocks_analyzed": successful_stocks,
                    "failed_stocks": failed_stocks
                }

            except Exception as e:
                logger.error(f"❌ [多股票市场分析师] Google模型分析失败: {e}")
                error_report = f"多股票分析失败: {str(e)}"

                return {
                    "messages": [("assistant", error_report)],
                    "multi_stocks_market_report": error_report,
                    "stocks_analyzed": [],
                    "failed_stocks": stock_list
                }
        else:
            # 非Google模型的处理
            logger.info(f"📊 [多股票市场分析师] 使用标准模型进行分析")

            try:
                prompt = ChatPromptTemplate.from_messages([
                    ("system", system_message),
                    ("human", "请开始多股票技术分析。")
                ])

                result = llm.invoke(prompt.format_messages())
                report = result.content

                logger.info(f"📊 [多股票市场分析师] 标准模型分析完成，报告长度: {len(report)}")

                return {
                    "messages": [result],
                    "multi_stocks_market_report": report,
                    "stocks_analyzed": successful_stocks,
                    "failed_stocks": failed_stocks
                }

            except Exception as e:
                logger.error(f"❌ [多股票市场分析师] 标准模型分析失败: {e}")
                error_report = f"多股票分析失败: {str(e)}"

                return {
                    "messages": [("assistant", error_report)],
                    "multi_stocks_market_report": error_report,
                    "stocks_analyzed": [],
                    "failed_stocks": stock_list
                }

    return multi_stocks_market_analyst_node


# 兼容性函数
def create_multi_stocks_market_analyst_react(llm, toolkit):
    """
    创建多股票市场分析师ReAct版本（为了兼容性）

    Args:
        llm: 语言模型
        toolkit: 工具包

    Returns:
        function: 多股票市场分析师节点函数
    """
    # 目前直接返回标准版本，如果需要ReAct特性可以后续扩展
    return create_multi_stocks_market_analyst(llm, toolkit)