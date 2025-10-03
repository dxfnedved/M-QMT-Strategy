# -*- coding: gbk -*-
# @Time    : 2025-09-18
# @Author  : Gemini AI
# @File    : fh_beta_optimized_trend.py
# @Software: QMT

import numpy as np
import talib

def init(context):
    """
    策略初始化函数
    """
    # 1. 标的与基准
    context.stock_code = '600498.SH'  # 烽火通信
    context.benchmark_code = '000300.SH'  # 市场基准：沪深300

    # 2. 参数设置
    context.market_ema_period = 150
    context.short_ema_period = 20
    context.long_ema_period = 60
    context.adx_period = 14
    context.adx_threshold = 20
    context.atr_period = 14
    context.risk_per_trade = 0.02
    context.atr_sizing_multiplier = 2
    context.atr_stop_multiplier = 2

    print("策略初始化完成：市场滤波与ATR动态仓位趋势策略")
    print(f"交易标的: {context.stock_code}, 市场基准: {context.benchmark_code}")


def handle_data(context, data):
    # 计算所需最大数据长度
    max_lookback = context.market_ema_period + 10

    # --- 获取个股历史数据 ---
    stock_data = context.get_market_data_ex(
        stock_code=context.stock_code,
        period='1d',
        field='close,high,low',
        count=max_lookback
    )
    if stock_data is None or len(stock_data) < context.market_ema_period:
        print("个股历史数据不足，跳过本周期")
        return

    # --- 获取基准历史数据 ---
    market_data = context.get_market_data_ex(
        stock_code=context.benchmark_code,
        period='1d',
        field='close',
        count=max_lookback
    )
    if market_data is None or len(market_data) < context.market_ema_period:
        print("基准指数历史数据不足，跳过本周期")
        return

    # 提取 numpy 数组（注意：get_market_data_ex 返回的是 DataFrame）
    stock_close = stock_data['close'].values.astype('f8')
    stock_high = stock_data['high'].values.astype('f8')
    stock_low = stock_data['low'].values.astype('f8')
    market_close = market_data['close'].values.astype('f8')

    # --- 计算技术指标 ---
    market_ema = talib.EMA(market_close, timeperiod=context.market_ema_period)
    short_ema = talib.EMA(stock_close, timeperiod=context.short_ema_period)
    long_ema = talib.EMA(stock_close, timeperiod=context.long_ema_period)
    adx = talib.ADX(stock_high, stock_low, stock_close, timeperiod=context.adx_period)
    atr = talib.ATR(stock_high, stock_low, stock_close, timeperiod=context.atr_period)

    # --- 策略逻辑 ---
    position = context.get_position(context.stock_code)

    # === 离场逻辑 ===
    if position and position.get('volume', 0) > 0:
        is_death_cross = short_ema[-2] > long_ema[-2] and short_ema[-1] < long_ema[-1]
        stop_loss_price = stock_close[-1] - context.atr_stop_multiplier * atr[-1]
        is_atr_stop_loss = stock_low[-1] < stop_loss_price

        if is_death_cross:
            print(f"【卖出信号】: {context.stock_code} 出现均线死叉，清仓。")
            context.order(context.stock_code, 'SELL', position['volume'], 'market')
            return

        if is_atr_stop_loss:
            print(f"【止损信号】: {context.stock_code} 价格跌破ATR止损线 {stop_loss_price:.2f}，清仓。")
            context.order(context.stock_code, 'SELL', position['volume'], 'market')
            return

    # === 入场逻辑 ===
    if not position or position.get('volume', 0) == 0:
        is_market_ok = market_close[-1] > market_ema[-1]
        is_golden_cross = short_ema[-2] < long_ema[-2] and short_ema[-1] > long_ema[-1]
        is_trend_strong = adx[-1] > context.adx_threshold

        if is_market_ok and is_golden_cross and is_trend_strong:
            total_capital = context.get_account_info().get('total_asset', 1000000)
            risk_amount = total_capital * context.risk_per_trade
            stop_loss_per_share = context.atr_sizing_multiplier * atr[-1]

            if stop_loss_per_share <= 0:
                return

            order_volume = int(risk_amount / stop_loss_per_share / 100) * 100
            if order_volume > 0:
                print(f"【买入信号】: 大盘向好 & 个股金叉 & ADX确认。")
                print(f"当前ATR: {atr[-1]:.2f}, 计划买入 {order_volume} 股。")
                context.order(context.stock_code, 'BUY', order_volume, 'market')


def on_order(context, order_info):
    pass

def on_trade(context, trade_info):
    print(f"成交回报: {trade_info}")