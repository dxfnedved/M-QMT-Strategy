# -*- coding: gbk -*-
# 海龟法则优化 V7.1 - 极简长周期均线择时策略 (已修正NameError)
# 核心哲学: 极度简化，降低频率，使用目标仓位函数根除BUG

import numpy as np
import talib

def init(ContextInfo):
    """
    策略初始化函数
    """
    ContextInfo.stock_code = '600498.SH'
    ContextInfo.accountID = 'minimalist_trend_v7_1'
    ContextInfo.set_universe([ContextInfo.stock_code])

    # === 策略核心参数 ===
    ContextInfo.ma_period = 60 # 唯一的核心择时指标：60日均线
    ContextInfo.atr_period = 20
    ContextInfo.trailing_stop_multiplier = 3.0 # ATR移动止盈乘数

    # === 仓位管理 ===
    ContextInfo.target_percent = 0.95 # 每次交易的目标仓位

    # === 状态变量 ===
    ContextInfo.position_type = 0  # 0:空仓, 1:多头, -1:空头
    ContextInfo.extremum_price = 0.0 # 记录入场后的最高/最低价
    ContextInfo.N = 0.0 # 记录入场时的ATR(N)值

    print("策略初始化完成：极简长周期均线择时策略 V7.1")

def handlebar(ContextInfo):
    """
    策略主逻辑函数
    """
    lookback = ContextInfo.ma_period + 5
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
    ma = talib.SMA(stock_close, timeperiod=ContextInfo.ma_period)
    atr = talib.ATR(stock_high, stock_low, stock_close, timeperiod=ContextInfo.atr_period)
    current_date = ContextInfo.get_bar_timetag(ContextInfo.barpos)

    # === 3. 策略逻辑判断 ===

    # --- A. 空仓时，检查开仓信号 ---
    if ContextInfo.position_type == 0:
        # 多头入场: 均线向上，且价格上穿均线
        if ma[-1] > ma[-2] and stock_close[-2] < ma[-2] and stock_close[-1] > ma[-1]:
            # 使用 order_target_percent 函数，QMT会自动处理资金和股数计算
            # 这是一个理想化的API，如果您的环境不支持，我们将需要回到手动管理模式
            try:
                order_target_percent(ContextInfo.stock_code, ContextInfo.target_percent, 'fix', stock_close[-1], ContextInfo, ContextInfo.accountID)
                
                # 更新状态
                ContextInfo.position_type = 1
                ContextInfo.extremum_price = stock_close[-1]
                ContextInfo.N = atr[-1]
                print(f"【开多仓】@{current_date}: 均线向上且价格上穿，目标仓位 {ContextInfo.target_percent*100}%")
                return
            except Exception as e:
                print(f"执行 order_target_percent 失败，可能您的QMT版本不支持: {e}")
                # 如果此API失败，说明我们必须回到V6.1的手动资金管理模式
                return
        
        # (空头入场逻辑... 保持跳过)

    # --- B. 持仓时，检查平仓信号 ---
    # 持有多头仓位
    if ContextInfo.position_type == 1:
        ContextInfo.extremum_price = max(ContextInfo.extremum_price, stock_high[-1])
        trailing_stop = ContextInfo.extremum_price - ContextInfo.trailing_stop_multiplier * ContextInfo.N
        
        # 唯一的离场条件：跌破ATR移动止盈线
        if stock_low[-1] < trailing_stop:
            try:
                order_target_percent(ContextInfo.stock_code, 0, 'fix', stock_close[-1], ContextInfo, ContextInfo.accountID)
                print(f"【平多仓】@{current_date}: 跌破移动止盈位({trailing_stop:.2f})，清仓")
                reset_state(ContextInfo) # 调用现在已定义的函数
                return
            except Exception as e:
                print(f"执行 order_target_percent 失败: {e}")
                return

# (*** 此处是针对 NameError 的最终修正 ***)
def reset_state(ContextInfo):
    """
    用于重置所有交易状态变量的辅助函数
    """
    ContextInfo.position_type = 0
    ContextInfo.extremum_price = 0.0
    ContextInfo.N = 0.0