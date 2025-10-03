//分别统计股票持仓和期货持仓的钱，通过
variable : 
maxHolding = 500, {最大允许持仓}
currHolding = 0,  {当前持仓数量}   
//adjustmentRatio = 0.1,  {调仓比例， 调仓数量 = 调仓比例 * 最大允许持仓，取上整}
adjustmentRatiobuy = 0.05,
adjustmentRatioshell = 0.05,
rankAdjust = 1,  
lastPrice[10] = 0,
stocknum[10]=0, //记录股票买卖数量
stockbuyprice[10]=0, //记录买入价格
stcokid_record[10]=0,// 记录stockid
lasthsprice=0,
maxhuiche1=0,maxhuiche2=0,record = 1,maxDhuiche=0,back=0,hedge_back=0,
fundmoney=200000000,stock_money=100000000,future_money=100000000;

//计算单股条件
ma20:=ma(c,20);
ma60:=ma(c,60);

x:=stkindi($zzz, '择时选股模型单股模型.x1', 0,6, 0, 4); //在此处选择K线类型，复权类型
                                                          
maxAdjustbuy := round(adjustmentRatiobuy * maxHolding+0.49);

maxAdjustshell := round(adjustmentRatioshell * maxHolding+0.49);

//指数当前价格
沪深300 := callstock('sh000300', vtclose, 6, 0),nodraw;

//计算拥有买点卖点的股票候选队列
buymmm[10] := 0;
sellmmm[10] := 0;

//当前股票市值
stock_capital:=0;

//当前组合盈亏比例
total_rise:=0;

for stock, stockid in $zzz do
begin
    
    stockInfo := getStockInfo(stock, 0);
    inHolding := isstockinholding(stock);  
    stockid_record[stock]:=stockid;

    if stockInfo.price <> 0 then
    begin
        lastPrice[stock] := stockInfo.price;
    end

    //单股中已经没有持仓，但组合中有持仓，则放入卖出备选
    if (stockInfo.holding = 0  or ma20<ma60)  and inHolding then 
    begin       
        groupPossibleSell(stock);//放入卖出备选
        //rankSell1 := extdatarank('收盘价倒数', 0,stock);//卖出选股因子1
        //rankSell2 := extdatarank('收盘价倒数', 0, stock);//卖出选股因子2
        sellRank :=1;// 0.7*ranksell1+0.3*ranksell2;//rankSell1;//两个选股因子的权重叠加，得出最终的权重，此处可扩展为多个选股因子
		while exist(sellmmm, sellRank) do
			sellRank := sellRank + rankAdjust; 
        sellmmm[sellRank] := stock;
        sss[sellRank] := stock;//根据最终的权重排序
    end

    //非持仓个股出现买点
    if not(inHolding and ma20>ma60) and  stockinfo.buy=1  then  
    begin
        groupPossibleBuy(stock);
       
        //rank1 := extdatarank('收盘价倒数', 0, stock);//选股因子1
        //rank2 := extdatarank('收盘价倒数', 0, stock);//选股因子2
        finalRank :=1;//0.5*rank1+0.5*rank2;//rank1;//两个选股因子的权重叠加，得出最终的权重，此处可扩展为多个选股因子
		while exist(buymmm, finalRank) do
			finalRank := finalRank + rankAdjust;
        
        buymmm[finalRank] := stock;
        ttt[finalRank] := stock;//根据最终的权重排序
    end

end
      //计算对冲收益
            
      if lasthsprice=0 then lasthsprice:=沪深300;
   
//卖出，不超过最大卖出比率
adjustSellNum := 0;
for item in sss do
begin
     stock:=sss[item];
     stockid:=stockid_record[stock];

     if adjustSellNum < maxAdjustshell and currHolding > 0 and isStockInHolding(sss[item])  then
     begin
        
        stockInfo := getStockInfo(stock, 0);
        
        succ := groupsell(stock);
        if succ then
        begin
            {计算当天调仓比例，以及持仓数量}   
            adjustSellNum := adjustSellNum + 1;
            currHolding := currHolding - 1;
            {计算盈亏}
            //股票盈亏
            sellprice:=stockInfo.price;
            sell_num:=stocknum[stock];  
            buyprice:=stockbuyprice[stock];    
            stock_money:=stock_money+sell_num*(sellprice-buyprice);    
              

        end
     end        
end

//买入，不超过最大买入比率
adjustBuyNum := 0;

for item in ttt do
begin
     stock:=ttt[item];
     stockid:=stockid_record[stock];
 
    if currHolding< maxHolding  and adjustBuyNum < maxAdjustbuy then
    begin
        stockInfo := getStockInfo(stock,0);
        groupBuy(stock);
           {计算当天调仓比例，以及持仓数量}   
           currHolding := currHolding + 1;
           adjustBuyNum := adjustBuyNum + 1;
            {计算买入量和买入价}
            //股票盈亏
              Stocknum[stock]:=stock_money/maxholding/stockInfo.price ;
              stockbuyprice[stock]:=stockInfo.price;              
             

    end
end

position:=currHolding/maxHolding;

future_money:=future_money*(1-(沪深300/lasthsprice-1)*position);

lasthsprice := 沪深300;

股票账户净资产:=stock_money,noaxis;

期货账户净资产:=future_money,noaxis;

总账户净资产:=stock_money+future_money,noaxis;

//...................1计算收益类指标...............
策略收益：(100*stock_money*2/fundmoney),colormagenta;

基准收益:100*沪深300/ref(沪深300,barpos-1),colorwhite;

对冲策略收益:=总账户净资产/fundmoney,colorgreen,nodraw;

年化收益率：MA（策略收益 - ref(策略收益，1)，barpos-1） * 250,colorgreen,nodraw; 

//..................2计算风险类指标..............
{Alpha,Beta}
diff_nav:=策略收益-ref(策略收益,1);
diff_benchmark:=基准收益-ref(基准收益,1);
diff:=diff_nav-diff_benchmark;

TE:=std(diff,barpos-1)*sqrt(252);

产品算术收益率:=(close+diff_nav)/(ref(close,1)+ref(diff_nav,1))-1;
基准算术收益率:=(close+diff_benchmark)/(ref(close,1)+ref(diff_benchmark,1))-1;

有效天数:=barslast(valid(策略收益)=0);

基准标准差:=std(基准算术收益率,有效天数-2);

BETA:covar(产品算术收益率,基准算术收益率，有效天数-2)/pow(基准标准差,2),colorgreen,nodraw;

Alpha：策略收益/100-0.035-BETA*（基准算术收益率-0.035)-1,colorgreen,nodraw;

超额收益率:=产品算术收益率-基准算术收益率;
平均超额收益率:=sum(超额收益率,0)/barpos*252;
Information_Ratio:平均超额收益率/TE,colorgreen,nodraw;
{最大回撤}
//2.2 最大回撤
back:=(hhv(策略收益,0)/策略收益-1);
max_back:=hhv(back,0);
对冲当天盈亏:=对冲策略收益-ref(对冲策略收益,1),colorgreen,nodraw；
//对冲最大回撤
hedge_back:=hhv(对冲策略收益,0)/对冲策略收益-1;
max_hedge_back:=hhv(hedge_back,0);

仓位比例:strcat(numtostr(100*position,2),'%'),colorgreen,nodraw；

收益波动率:std(产品算术收益率,barpos-2）* sqrt(252),colorgreen,nodraw; 

基准波动率:std(基准算术收益率,barpos-2）* sqrt(252),colorgreen,nodraw; 


Sharp比率: 年化收益率/ 收益波动率 ,colorgreen,nodraw; 

策略最大回撤：max_back,colorgreen,nodraw；

对冲策略最大回撤:=max_hedge_back,colorgreen,nodraw;

策略收益风险比：年化收益率/策略最大回撤,colorgreen,nodraw;




