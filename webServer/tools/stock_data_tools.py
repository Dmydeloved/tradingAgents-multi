# -------------------
# 股票数据获取工具
# 使用 akshare 数据源
# -------------------
import akshare as ak
import pandas as pd
from typing import Optional, Union, List, Dict
from datetime import datetime

from langchain_core.tools import tool

# from tradingagents.utils.tool_logging import log_tool_call


class StockDataFetcher:
    """
    股票数据获取工具类
    使用 akshare 作为数据源，根据股票代码、时间范围和时间间隔获取股票数据
    """

    def __init__(self):
        """初始化股票数据获取器"""
        pass

    @staticmethod
    def _parse_datetime(dt_str: str) -> datetime:
        """
        解析日期时间字符串，支持多种格式

        支持的格式：
        - "YYYY-MM-DD HH:MM:SS"
        - "YYYY-MM-DD HH:MM"
        - "YYYY-MM-DD"
        - "YYYYMMDD HH:MM:SS"
        - "YYYYMMDD HH:MM"
        - "YYYYMMDD"
        """
        dt_str = dt_str.strip()
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y-%m-%d",
            "%Y%m%d %H:%M:%S",
            "%Y%m%d %H:%M",
            "%Y%m%d",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(dt_str, fmt)
            except ValueError:
                continue

        raise ValueError(f"无法解析日期时间格式: {dt_str}")

    @staticmethod
    @tool
    # @log_tool_call(tool_name="get_stock_data", log_args=True)

    def get_stock_data(
            stock_codes: List[str],  # 改为列表类型，支持多股票代码
            start_time: str,
            end_time: str,
            period: str = "1d",
            adjust: str = ""
    ) -> Dict[str, Optional[pd.DataFrame]]:
        """
        获取多只股票的历史数据（支持日级别和分钟级别）

        Args:
            stock_codes: 股票代码列表，例如 ["000001", "600036"] 或 ["sh000001", "sz000002"]
            start_time: 开始时间，格式支持：
                - "YYYY-MM-DD HH:MM:SS"
                - "YYYY-MM-DD HH:MM"
                - "YYYY-MM-DD"
                - "YYYYMMDD HH:MM:SS" 等
            end_time: 结束时间，格式同 start_time
            period: 数据周期
                - "1d": 日线数据（默认）
                - "1w": 周线数据
                - "1M": 月线数据
                - "1m": 1分钟
                - "5m": 5分钟
                - "15m": 15分钟
                - "30m": 30分钟
                - "60m": 60分钟
            adjust: 复权类型（仅对日线及以上有效）
                - "": 不复权（默认）
                - "qfq": 前复权
                - "hfq": 后复权

        Returns:
            Dict[str, Optional[pd.DataFrame]]: 键为股票代码，值为对应的数据帧（失败时为 None）

        Example:
            >>> # 获取多只股票日线数据
            >>> data = get_stock_data(
            ...     ["000001", "600036"],
            ...     "2024-01-01",
            ...     "2024-01-31",
            ...     period="1d",
            ...     adjust="qfq"
            ... )
            >>> # 获取多只股票分钟数据
            >>> data = get_stock_data(
            ...     ["000001", "600036"],
            ...     "2024-01-15 09:30:00",
            ...     "2024-01-15 15:00:00",
            ...     period="5m"
            ... )
        """
        # 存储所有股票的结果
        results = {}

        # 解析时间（只解析一次，所有股票共用相同时间参数）
        try:
            start_dt = StockDataFetcher._parse_datetime(start_time)
            end_dt = StockDataFetcher._parse_datetime(end_time)
        except Exception as e:
            print(f"时间解析失败: {str(e)}")
            # 所有股票均返回None
            return {code: None for code in stock_codes}

        # 判断周期类型（日线/分钟线）
        is_minute_level = period.endswith('m') and period[:-1].isdigit()

        # 遍历股票列表，逐一获取数据
        for code in stock_codes:
            try:
                if is_minute_level:
                    # 分钟级别数据
                    data = StockDataFetcher._get_minute_data(
                        code, start_dt, end_dt, period
                    )
                else:
                    # 日线及以上级别数据
                    data = StockDataFetcher._get_daily_data(
                        code, start_dt, end_dt, period, adjust
                    )
                results[code] = data
            except Exception as e:
                print(f"获取股票数据失败 [{code}]: {str(e)}")
                results[code] = None  # 单只股票失败不影响其他股票

        return results

    @staticmethod
    def _get_daily_data(
        stock_code: str,
        start_dt: datetime,
        end_dt: datetime,
        period: str,
        adjust: str
    ) -> Optional[pd.DataFrame]:
        """获取日线及以上级别的数据"""
        start_date = start_dt.strftime("%Y%m%d")
        end_date = end_dt.strftime("%Y%m%d")

        # 映射周期参数
        period_map = {
            "1d": "daily",
            "daily": "daily",
            "1w": "weekly",
            "weekly": "weekly",
            "1M": "monthly",
            "monthly": "monthly",
        }

        ak_period = period_map.get(period)
        if not ak_period:
            raise ValueError(
                f"不支持的周期类型: {period}，"
                f"请使用 '1d'(日线), '1w'(周线), '1M'(月线) 或分钟级别 '1m', '5m', '15m', '30m', '60m'"
            )

        df = ak.stock_zh_a_hist(
            symbol=stock_code,
            start_date=start_date,
            end_date=end_date,
            adjust=adjust,
            period=ak_period
        )

        return df

    @staticmethod
    def _get_minute_data(
        stock_code: str,
        start_dt: datetime,
        end_dt: datetime,
        period: str
    ) -> Optional[pd.DataFrame]:
        """获取分钟级别的数据"""
        # 提取分钟数
        minute_value = period[:-1]

        # akshare 支持的分钟周期
        supported_minutes = ["1", "5", "15", "30", "60"]
        if minute_value not in supported_minutes:
            raise ValueError(
                f"不支持的分钟周期: {period}，"
                f"请使用 '1m', '5m', '15m', '30m', '60m'"
            )

        # akshare 的分钟数据接口获取的是当日数据
        # 如果需要历史多日的分钟数据，需要特殊处理
        df = ak.stock_zh_a_hist_min_em(
            symbol=stock_code,
            period=minute_value,
            adjust=""
        )

        if df is None or df.empty:
            return None

        # 确保时间列存在并转换为 datetime
        time_column = None
        for col in ['时间', 'datetime', '日期']:
            if col in df.columns:
                time_column = col
                break

        if time_column:
            df[time_column] = pd.to_datetime(df[time_column])

            # 根据时间范围筛选数据
            df = df[
                (df[time_column] >= start_dt) &
                (df[time_column] <= end_dt)
            ]

        return df

    @staticmethod
    def get_stock_realtime(stock_code: str) -> Optional[pd.DataFrame]:
        """
        获取股票实时行情数据

        Args:
            stock_code: 股票代码，例如 "000001"

        Returns:
            pd.DataFrame: 实时行情数据
            失败时返回 None

        Example:
            >>> fetcher = StockDataFetcher()
            >>> realtime_data = fetcher.get_stock_realtime("000001")
        """
        try:
            df = ak.stock_zh_a_spot_em()
            stock_data = df[df['代码'] == stock_code]
            return stock_data
        except Exception as e:
            print(f"获取实时行情失败 [{stock_code}]: {str(e)}")
            return None

    @staticmethod
    def get_stock_minute_data(
        stock_code: str,
        period: str = "1"
    ) -> Optional[pd.DataFrame]:
        """
        获取股票分钟级别数据（当日）

        Args:
            stock_code: 股票代码，例如 "000001"
            period: 分钟周期，可选 "1", "5", "15", "30", "60"

        Returns:
            pd.DataFrame: 分钟级别数据
            失败时返回 None

        Example:
            >>> fetcher = StockDataFetcher()
            >>> minute_data = fetcher.get_stock_minute_data("000001", period="5")
        """
        try:
            df = ak.stock_zh_a_hist_min_em(
                symbol=stock_code,
                period=period
            )
            return df
        except Exception as e:
            print(f"获取分钟数据失败 [{stock_code}]: {str(e)}")
            return None

    @staticmethod
    def get_stock_info(stock_code: str) -> Optional[dict]:
        """
        获取股票基本信息

        Args:
            stock_code: 股票代码

        Returns:
            dict: 股票基本信息字典
            失败时返回 None

        Example:
            >>> fetcher = StockDataFetcher()
            >>> info = fetcher.get_stock_info("000001")
        """
        try:
            df = ak.stock_individual_info_em(symbol=stock_code)
            info_dict = dict(zip(df['item'], df['value']))
            return info_dict
        except Exception as e:
            print(f"获取股票信息失败 [{stock_code}]: {str(e)}")
            return None

    @staticmethod
    def validate_stock_code(stock_code: str) -> bool:
        """
        验证股票代码是否有效

        Args:
            stock_code: 股票代码

        Returns:
            bool: 有效返回 True，否则返回 False
        """
        try:
            # 尝试获取股票信息来验证代码是否有效
            df = ak.stock_individual_info_em(symbol=stock_code)
            return df is not None and not df.empty
        except:
            return False


# 便捷函数
def fetch_stock_data(
    stock_code: str,
    start_time: str,
    end_time: str,
    period: str = "1d",
    adjust: str = ""
) -> Optional[pd.DataFrame]:
    """
    便捷函数：获取股票历史数据

    Args:
        stock_code: 股票代码
        start_time: 开始时间（支持精确到秒）
        end_time: 结束时间（支持精确到秒）
        period: 数据周期 ("1d", "1w", "1M", "1m", "5m", "15m", "30m", "60m")
        adjust: 复权类型 ("", "qfq", "hfq")

    Returns:
        pd.DataFrame: 股票数据

    Example:
        >>> # 获取日线数据
        >>> data = fetch_stock_data("000001", "2024-01-01", "2024-01-31", period="1d")
        >>> # 获取分钟数据
        >>> data = fetch_stock_data("000001", "2024-01-15 09:30:00", "2024-01-15 15:00:00", period="5m")
    """
    fetcher = StockDataFetcher()
    return fetcher.get_stock_data(stock_code, start_time, end_time, period, adjust)


def fetch_realtime_data(stock_code: str) -> Optional[pd.DataFrame]:
    """
    便捷函数：获取股票实时数据

    Args:
        stock_code: 股票代码

    Returns:
        pd.DataFrame: 实时行情数据

    Example:
        >>> data = fetch_realtime_data("000001")
    """
    fetcher = StockDataFetcher()
    return fetcher.get_stock_realtime(stock_code)


if __name__ == "__main__":
    # 测试示例
    fetcher = StockDataFetcher()

    # 测试1：获取日线数据（前复权）
    print("=" * 50)
    print("测试1：获取日线数据（前复权）")
    print("=" * 50)
    daily_data = fetcher.get_stock_data(
        stock_code="600519",
        start_time="2024-01-01",
        end_time="2024-01-31",
        period="1d",
        adjust="qfq"
    )
    if daily_data is not None:
        print(daily_data.head())
        print(f"\n数据行数: {len(daily_data)}")

    # 测试2：获取分钟数据
    print("\n" + "=" * 50)
    print("测试2：获取5分钟数据")
    print("=" * 50)
    minute_data = fetcher.get_stock_data(
        stock_code="600519",
        start_time="2025-11-14 09:30:00",
        end_time="2025-11-14 14:00:00",
        period="5m"
    )
    if minute_data is not None:
        print(minute_data.head())
        print(f"\n数据行数: {len(minute_data)}")

    # 测试3：获取股票基本信息
    print("\n" + "=" * 50)
    print("测试3：获取股票基本信息")
    print("=" * 50)
    info = fetcher.get_stock_info("600519")
    if info:
        for key, value in list(info.items())[:10]:  # 只显示前10条
            print(f"{key}: {value}")

    # 测试4：使用便捷函数
    print("\n" + "=" * 50)
    print("测试4：使用便捷函数获取周线数据")
    print("=" * 50)
    weekly_data = fetch_stock_data(
        stock_code="600519",
        start_time="2024-01-01",
        end_time="2024-03-31",
        period="1w"
    )
    if weekly_data is not None:
        print(weekly_data.head())
        print(f"\n数据行数: {len(weekly_data)}")
