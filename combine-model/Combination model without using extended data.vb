variable : maxHolding = 8, currHolding = 0, profit = 0, floatProfit = 0, dc[10] = 0, hs300 = 0, floatHs300 = 0;

//计算单股条件 
x:=stkindi($zzz, '单股模型示例.x1', 0, 6);

hs300c := callstock('sh000300', vtclose, 6, 0);
//卖出
for stock in $zzz do
begin
    stockInfo := getStockInfo(stock);
    //持仓个股出现卖点，则卖出
    if stockInfo.sell = 1 and isStockInHolding(stock) then begin
        stockHolding := getHoldingInfo(stock);
        succ := groupsell(stock);
        if succ then begin
	weight := getWeight(stock);
           currHolding := currHolding - 1;   
           thisProfit := (stockInfo.price - stockHolding.buyPrice) / stockHolding.buyPrice * weight;
           profit := profit + thisProfit;
           thishsprofit := (hs300c - dc[stock]) / dc[stock] * weight;
           hs300 := hs300 + thishsprofit;
        end
    end

    //非持仓个股出现买点，则放入买入备选
    if stockInfo.buy = 1 and not(isStockInHolding(stock)) then begin
        groupPossibleBuy(stock);
        if currHolding < maxHolding then begin
            groupBuy(stock);
	weight := getWeight(stock);
            currHolding := currHolding + 1;
            dc[stock] := hs300c;
        end
    end
end

curProfit := getholdingprofit(maxHolding);
floatProfit := profit + curProfit;

currHS300Profit := 0;
for stock in $zzz do
begin
    if isstockinholding(stock) then begin
        weight := getWeight(stock);
        currHS300Profit := currHS300Profit + (hs300c - dc[stock]) / dc[stock] * weight;
    end
end

floatHS300 := hs300 + currHS300Profit;

收益 : profit;
净值 : floatProfit;
对应指数收益 : hs300;
对应指数净值 : floatHS300;
对冲收益 : 收益 - 对应指数收益, noaxis;
对冲收益净值 : 净值 - 对应指数净值, noaxis;
个股 : currHolding, nodraw;