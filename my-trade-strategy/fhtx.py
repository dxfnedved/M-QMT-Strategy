# -*- coding: gbk -*-
# 海龟法则优化 V6.1 - 多空双向策略 (终极手动管理版)
# 核心修正: 移除所有账户API，改为完全手动追踪可用资金和持仓状态

import numpy as np
import talib

def init(ContextInfo):
    """
    策略初始化函数
    """
    ContextInfo.stock_code = '600498.SH'
    ContextInfo.accountID = 'turtle_long_short_manual'
    ContextInfo.set_universe([ContextInfo.stock_code])

    # === 策略核心参数 ===
    ContextInfo.long_entry_period = 40
    ContextInfo.short_entry_period = 20
    ContextInfo.atr_period = 20
    ContextInfo.risk_percent = 0.015
    ContextInfo.initial_stop_multiplier = 2.0
    ContextInfo.trailing_stop_multiplier = 2.5

    # === 状态变量 (完全手动管理) ===
    ContextInfo.available_cash = ContextInfo.capital # **核心：手动创建并初始化可用资金**
    ContextInfo.position_type = 0
    ContextInfo.current_volume = 0
    ContextInfo.entry_price = 0.0
    ContextInfo.initial_stop_price = 0.0
    ContextInfo.extremum_price = 0.0
    ContextInfo.N = 0.0

    print("策略初始化完成：多空双向海龟交易策略 V6.1 (终极手动管理版)")

def handlebar(ContextInfo):
    """
    策略主逻辑函数
    """
    lookback = max(ContextInfo.long_entry_period, ContextInfo.short_entry_period) + 5
    if ContextInfo.barpos < lookback:
        return

    # === 1. 数据准备 ===
    try:
        stock_close = np.array(ContextInfo.get_history_data(lookback, '1d', 'close', 1)[ContextInfo.stock_code], dtype='f8')
        stock_high = np.array(ContextInfo.get_history_data(lookback, '1d', 'high', 1)[ContextInfo.stock_code], dtype='f8')
        stock_low = np.array(ContextInfo.get_history_data(lookback, '1d', 'low', 1)[ContextInfo.stock_code], dtype='f8')
    except Exception:
        return

    # === 2. 计算指标 ===
    atr = talib.ATR(stock_high, stock_low, stock_close, timeperiod=ContextInfo.atr_period)
    donchian_high = talib.MAX(stock_high[:-1], timeperiod=ContextInfo.long_entry_period)
    donchian_low = talib.MIN(stock_low[:-1], timeperiod=ContextInfo.short_entry_period)
    current_date = ContextInfo.get_bar_timetag(ContextInfo.barpos)

    # === 3. 策略逻辑判断 ===

    # --- A. 空仓时，检查开仓信号 ---
    if ContextInfo.position_type == 0:
        # 检查做多信号
        if stock_close[-1] > donchian_high[-1]:
            # (*** 关键BUG修复：使用手动追踪的资金 ***)
            total_asset = ContextInfo.available_cash # 近似等于总资产
            ContextInfo.N = atr[-1]
            if ContextInfo.N <= 0: return
            
            stop_per_share = ContextInfo.initial_stop_multiplier * ContextInfo.N
            risk_amount = total_asset * ContextInfo.risk_percent
            volume_to_buy = int(risk_amount / stop_per_share / 100) * 100

            if volume_to_buy > 0 and (volume_to_buy * stock_close[-1] <= total_asset):
                entry_price = stock_close[-1]
                order_shares(ContextInfo.stock_code, volume_to_buy, 'fix', entry_price, ContextInfo, ContextInfo.accountID)
                
                ContextInfo.position_type = 1
                ContextInfo.current_volume = volume_to_buy
                ContextInfo.entry_price = entry_price
                ContextInfo.initial_stop_price = entry_price - stop_per_share
                ContextInfo.extremum_price = entry_price
                ContextInfo.available_cash -= volume_to_buy * entry_price # **手动更新资金**

                print(f"【开多仓】@{current_date}: 突破{ContextInfo.long_entry_period}日高点，买入 {volume_to_buy} 股")
                return
        
        # 检查做空信号
        if stock_close[-1] < donchian_low[-1]:
            total_asset = ContextInfo.available_cash
            ContextInfo.N = atr[-1]
            if ContextInfo.N <= 0: return

            stop_per_share = ContextInfo.initial_stop_multiplier * ContextInfo.N
            risk_amount = total_asset * ContextInfo.risk_percent
            volume_to_sell = int(risk_amount / stop_per_share / 100) * 100
            
            if volume_to_sell > 0:
                entry_price = stock_close[-1]
                order_shares(ContextInfo.stock_code, -volume_to_sell, 'fix', entry_price, ContextInfo, ContextInfo.accountID)

                ContextInfo.position_type = -1
                ContextInfo.current_volume = volume_to_sell
                ContextInfo.entry_price = entry_price
                ContextInfo.initial_stop_price = entry_price + stop_per_share
                ContextInfo.extremum_price = entry_price
                
                print(f"【开空仓】@{current_date}: 跌破{ContextInfo.short_entry_period}日低点，卖出 {volume_to_sell} 股")
                return

    # --- B. 持仓时，检查平仓信号 ---
    # 持有多头仓位
    if ContextInfo.position_type == 1:
        ContextInfo.extremum_price = max(ContextInfo.extremum_price, stock_high[-1])
        trailing_stop = ContextInfo.extremum_price - ContextInfo.trailing_stop_multiplier * ContextInfo.N
        
        if stock_low[-1] < trailing_stop or stock_low[-1] < ContextInfo.initial_stop_price:
            sell_price = stock_close[-1]
            order_shares(ContextInfo.stock_code, -ContextInfo.current_volume, 'fix', sell_price, ContextInfo, ContextInfo.accountID)
            ContextInfo.available_cash += ContextInfo.current_volume * sell_price # **手动更新资金**
            print(f"【平多仓】@{current_date}: 触发移动止盈/止损，清仓")
            reset_state(ContextInfo)
            return
            
    # 持有空头仓位
    if ContextInfo.position_type == -1:
        ContextInfo.extremum_price = min(ContextInfo.extremum_price, stock_low[-1])
        trailing_stop = ContextInfo.extremum_price + ContextInfo.trailing_stop_multiplier * ContextInfo.N

        if stock_high[-1] > trailing_stop or stock_high[-1] > ContextInfo.initial_stop_price:
            buy_price = stock_close[-1]
            order_shares(ContextInfo.stock_code, ContextInfo.current_volume, 'fix', buy_price, ContextInfo, ContextInfo.accountID)
            # **手动更新资金**
            profit = (ContextInfo.entry_price - buy_price) * ContextInfo.current_volume
            ContextInfo.available_cash += profit
            print(f"【平空仓】@{current_date}: 触发移动止盈/止损，清仓")
            reset_state(ContextInfo)
            return

def reset_state(ContextInfo):
    """
    重置所有交易状态变量的辅助函数
    """
    ContextInfo.position_type = 0
    ContextInfo.current_volume = 0
    ContextInfo.entry_price = 0.0
    ContextInfo.initial_stop_price = 0.0
    ContextInfo.extremum_price = 0.0
    ContextInfo.N = 0.0