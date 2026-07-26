import akshare as ak
import pandas as pd

# -------------------------- 关键：设置pandas显示参数，取消省略 --------------------------
# 显示所有行（取消行省略）
pd.set_option('display.max_rows', None)
# 显示所有列（取消列省略）
pd.set_option('display.max_columns', None)
# 取消列宽限制（避免列内容被截断）
pd.set_option('display.width', None)
# 取消单元格内容截断（显示完整内容）
pd.set_option('display.max_colwidth', None)

# -------------------------- 日线数据 --------------------------
df_daily = ak.stock_zh_a_hist(symbol='000001', period="daily", adjust="qfq")
print("=== 日线数据（最后N行）===")
print(df_daily.tail())  # tail()默认显示最后5行，可传参数如tail(10)显示最后10行

# -------------------------- 5分钟线数据 --------------------------
df_5min = ak.stock_zh_a_hist_min_em(
    symbol='000001',
    period="5",
    adjust="qfq"
)
print("\n=== 5分钟线数据（最后N行）===")
print(df_5min.tail())
#
# import akshare as ak
#
# stock_board_industry_summary_ths_df = ak.stock_board_industry_summary_ths()
# print(stock_board_industry_summary_ths_df)
# import akshare as ak

import akshare as ak

df = ak.stock_board_industry_summary_ths()
print(df)
