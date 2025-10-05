# -*- coding: gbk -*-
# CPO趋势策略 V3.1 - 双均线过滤的动态仓位版 (已修正SyntaxError)
# 核心优化: 引入双均线过滤，并根据波动率动态调整仓位以控制回撤

import numpy as np
import talib

def init(ContextInfo):
    """
    策略初始化函数
    """
    ContextInfo.stock_code = '300502.SZ'
    ContextInfo.accountID = 'cpo_dynamic_pos_v3_1'
    ContextInfo.set_universe([ContextInfo.stock_code])

    # === 策略核心参数 ===
    ContextInfo.ma_short_period = 20
    ContextInfo.ma_long_period = 60
    ContextInfo.vol_multiple = 1.2
    ContextInfo.atr_period = 14
    ContextInfo.drawdown_threshold = 0.20

    # === 动态仓位参数 ===
    ContextInfo.volatility_low = 0.03
    ContextInfo.volatility_high = 0.05
    ContextInfo.position_high = 0.90
    ContextInfo.position_mid = 0.60
    ContextInfo.position_low = 0.30

    # === 状态变量 (手动管理) ===
    ContextInfo.available_cash = ContextInfo.capital
    ContextInfo.current_volume = 0
    ContextInfo.highest_high = 0.0

    print("策略初始化完成：CPO动态仓位趋势策略 V3.1")

def handlebar(ContextInfo):
    """
    策略主逻辑函数
    """
    lookback = ContextInfo.ma_long_period + 10
    if ContextInfo.barpos < lookback:
        return

    # === 1. 数据准备 ===
    try:
        stock_close = np.array(ContextInfo.get_history_data(lookback, '1d', 'close', 1)[ContextInfo.stock_code], dtype='f8')
        stock_high = np.array(ContextInfo.get_history_data(lookback, '1d', 'high', 1)[ContextInfo.stock_code], dtype='f8')
        stock_low = np.array(ContextInfo.get_history_data(lookback, '1d', 'low', 1)[ContextInfo.stock_code], dtype='f8')
        stock_volume = np.array(ContextInfo.get_history_data(lookback, '1d', 'volume', 1)[ContextInfo.stock_code], dtype='f8')
    except Exception:
        return

    # === 2. 计算指标 ===
    ema_short = talib.EMA(stock_close, timeperiod=ContextInfo.ma_short_period)
    ema_long = talib.EMA(stock_close, timeperiod=ContextInfo.ma_long_period)
    vol_ma20 = talib.SMA(stock_volume, timeperiod=20)
    atr = talib.ATR(stock_high, stock_low, stock_close, timeperiod=ContextInfo.atr_period)
    
    current_date = ContextInfo.get_bar_timetag(ContextInfo.barpos)
    current_price = stock_close[-1]

    # === 3. 策略逻辑判断 ===

    # --- A. 入场逻辑 ---
    if ContextInfo.current_volume == 0:
        is_bullish_structure = ema_short[-1] > ema_long[-1]
        crossover = stock_close[-2] < ema_short[-2] and current_price > ema_short[-1]
        volume_ok = stock_volume[-1] > vol_ma20[-1] * ContextInfo.vol_multiple

        if is_bullish_structure and crossover and volume_ok:
            volatility = atr[-1] / current_price if current_price > 0 else 0
            target_position = 0
            if volatility < ContextInfo.volatility_low:
                target_position = ContextInfo.position_high
            elif volatility < ContextInfo.volatility_high:
                target_position = ContextInfo.position_mid
            else:
                target_position = ContextInfo.position_low
                
            amount_to_invest = ContextInfo.available_cash * target_position
            volume_to_buy = int(amount_to_invest / current_price / 100) * 100

            if volume_to_buy > 0:
                order_shares(ContextInfo.stock_code, volume_to_buy, 'fix', current_price, ContextInfo, ContextInfo.accountID)
                
                ContextInfo.current_volume = volume_to_buy
                ContextInfo.highest_high = current_price
                ContextInfo.available_cash -= volume_to_buy * current_price

                print(f"【买入信号】@{current_date}: 结构性牛市中上穿，买入 {volume_to_buy} 股 (仓位: {target_position*100}%)")
                return

    # --- B. 离场逻辑 ---
    if ContextInfo.current_volume > 0:
        ContextInfo.highest_high = max(ContextInfo.highest_high, stock_high[-1])
        current_drawdown = (ContextInfo.highest_high - current_price) / ContextInfo.highest_high if ContextInfo.highest_high > 0 else 0

        exit_by_cross = ema_short[-1] < ema_long[-1]
        exit_by_drawdown = current_drawdown > ContextInfo.drawdown_threshold

        if exit_by_cross or exit_by_drawdown:
            sell_price = current_price
            volume_to_sell = ContextInfo.current_volume
            reason = "均线死叉" if exit_by_cross else "高点回撤止盈"

            order_shares(ContextInfo.stock_code, -volume_to_sell, 'fix', sell_price, ContextInfo, ContextInfo.accountID)
            
            ContextInfo.available_cash += volume_to_sell * sell_price
            
            # (*** 此处是针对 SyntaxError 的最终修正 ***)
            # 将 reset_state 函数的逻辑直接“内联”到这里
            ContextInfo.current_volume = 0
            ContextInfo.highest_high = 0.0
            
            print(f"【卖出信号】@{current_date}: {reason}，清仓 {volume_to_sell} 股")
            return

# (已移除独立的 reset_state 函数)