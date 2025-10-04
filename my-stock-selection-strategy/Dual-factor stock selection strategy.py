#coding:gbk
"""
【双因子选股策略 - 终极运行版 V7.0】

核心思想:
本策略为确保在所有QMT环境中都能运行的最终版本。
根据 `get_positions` 不存在的错误，策略已完全重构为【手动持仓追踪】模式。
这是最原始但最可靠的方式，能绕开所有不兼容的API。
策略核心【技术突破 + 双因子（动量、低波动）】模型保持不变。
"""
import pandas as pd
import numpy as np

# QMT平台内置交易函数声明，避免静态分析工具报错
# 这些函数在QMT运行环境中是自动提供的
def order_target_percent(*args, **kwargs):
    """QMT平台内置函数，此处仅为满足静态分析工具要求"""
    pass

def init(ContextInfo):
    """
    策略初始化函数
    """
    # 1. 基础设置
    ContextInfo.s = ContextInfo.get_sector('000300.SH')
    ContextInfo.set_universe(ContextInfo.s)
    ContextInfo.accountID = 'manual_holding_strategy'
    
    # (*** 针对 get_positions 错误的核心修正 ***)
    # 2. 手动持仓追踪：创建一个集合来记录当前持有的股票
    ContextInfo.current_holdings = set()
    
    # 3. 策略核心参数
    ContextInfo.rebalance_period = 20
    ContextInfo.num_of_stocks_to_hold = 10
    
    # 4. 双因子权重
    ContextInfo.factor_weights = {
        'momentum': 0.6,
        'volatility': 0.4
    }

def handlebar(ContextInfo):
    """
    策略主逻辑函数
    """
    d = ContextInfo.barpos
    
    # ================= 调仓周期判断 =================
    if d <= 60 or d % ContextInfo.rebalance_period != 0:
        return

    print(f"\n========【调仓日: 第 {d} 根K线】========")
    
    # ================= 选股流程 =================
    stock_pool = list(ContextInfo.s)
    buy_candidate_list = signal_filter(stock_pool, ContextInfo)
    print(f"步骤1: 技术信号过滤后，剩余 {len(buy_candidate_list)} 支股票")
    if not buy_candidate_list:
        print("无符合技术信号的股票，本次不调仓。")
        return

    ranked_stocks = get_two_factor_ranked_stocks(buy_candidate_list, ContextInfo)
    if ranked_stocks.empty:
        print("双因子评分后无可选股票，本次不调仓。")
        return
    
    target_stocks = ranked_stocks.head(ContextInfo.num_of_stocks_to_hold).index.tolist()
    print(f"步骤2: 双因子评分选出 Top {len(target_stocks)}: {target_stocks}")

    # ================= 交易执行 (使用手动持仓追踪) =================
    # 将目标持仓也转换为集合，方便进行集合运算
    target_holdings_set = set(target_stocks)
    
    # --- 卖出操作 ---
    # 使用集合的差集运算，找出需要卖出的股票
    stocks_to_sell = ContextInfo.current_holdings - target_holdings_set
    if stocks_to_sell:
        print(f"准备卖出: {list(stocks_to_sell)}")
        for stock in stocks_to_sell:
            order_target_percent(stock, 0, ContextInfo, ContextInfo.accountID)
            # 手动更新持仓记录：从集合中移除
            if stock in ContextInfo.current_holdings:
                 ContextInfo.current_holdings.remove(stock)

    # --- 买入/调仓操作 ---
    if target_stocks:
        print(f"准备买入/调仓: {target_stocks}")
        weight_per_stock = 1.0 / len(target_stocks)
        for stock in target_stocks:
            order_target_percent(stock, weight_per_stock, ContextInfo, ContextInfo.accountID)
            # 手动更新持仓记录：向集合中添加
            ContextInfo.current_holdings.add(stock)
            
    print(f"当前手动记录的持仓: {list(ContextInfo.current_holdings)}")
    print("========【本轮调仓结束】========")


def signal_filter(stock_list, ContextInfo):
    buy_candidates = []
    if not stock_list: return []
    data_high = ContextInfo.get_history_data(22, '1d', 'high', 3)
    data_high_pre = ContextInfo.get_history_data(2, '1d', 'high', 3)
    for k in stock_list:
        try:
            if k in data_high and k in data_high_pre and len(data_high[k]) == 22 and len(data_high_pre[k]) == 2:
                if data_high_pre[k][-2] > max(data_high[k][:-2]):
                    buy_candidates.append(k)
        except Exception:
            continue
    return buy_candidates

def get_two_factor_ranked_stocks(stock_list, ContextInfo):
    if not stock_list: return pd.DataFrame()
    df = pd.DataFrame(index=stock_list)
    close_data_60 = ContextInfo.get_history_data(61, '1d', 'close', 1)
    df['momentum'] = df.index.map(lambda s: (close_data_60[s][-1] / close_data_60[s][0] - 1) if s in close_data_60 and len(close_data_60[s]) == 61 else np.nan)
    df['volatility'] = df.index.map(lambda s: calculate_atr(s, 20, ContextInfo))
    df.dropna(inplace=True)
    if df.empty: return df
    df['momentum_rank'] = df['momentum'].rank(pct=True)
    df['volatility_rank'] = df['volatility'].rank(ascending=False, pct=True)
    weights = ContextInfo.factor_weights
    df['total_score'] = (df['momentum_rank'] * weights['momentum'] +
                         df['volatility_rank'] * weights['volatility'])
    return df.sort_values(by='total_score', ascending=False)

def calculate_atr(stock, timeperiod, ContextInfo):
    try:
        high_history = ContextInfo.get_history_data(timeperiod + 1, '1d', 'high', 1)
        low_history = ContextInfo.get_history_data(timeperiod + 1, '1d', 'low', 1)
        close_history = ContextInfo.get_history_data(timeperiod + 1, '1d', 'close', 1)
        if (stock not in high_history or len(high_history[stock]) < timeperiod + 1 or
            stock not in low_history or len(low_history[stock]) < timeperiod + 1 or
            stock not in close_history or len(close_history[stock]) < timeperiod + 1):
            return np.nan
        high = np.array(high_history[stock])
        low = np.array(low_history[stock])
        close = np.array(close_history[stock])
        tr1 = high[1:] - low[1:]
        tr2 = np.abs(high[1:] - close[:-1])
        tr3 = np.abs(low[1:] - close[:-1])
        tr = np.maximum(tr1, np.maximum(tr2, tr3))
        return np.mean(tr)
    except Exception as e:
        print(f"计算ATR时发生错误, 股票代码: {stock}, 错误信息: {e}")
        return np.nan