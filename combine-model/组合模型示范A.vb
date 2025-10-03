variable :      
    
maxHolding =80, {最大允许持仓}
currHolding = 0,  {当前持仓数量}
profit1 = 1,      {复利收益}
profit2 = 1,      {单利收益}  
//dc[10] = 0,       {用于对冲个股的指数的买入价格}  
hs3001 = 1,       {对冲收益}
hs3002 = 1,    {对冲净值}
fullholding =0，  {是否满仓， 0: 不满仓， 1: 每周期都满仓} 
//adjustmentRatio = 0.1,  {调仓比例， 调仓数量 = 调仓比例 * 最大允许持仓，取上整}

rankAdjust = 0.0001,
lastPrice[10] = 0,
lastHsPrice = 0,
maxhuiche1=0,maxhuiche2=0,
fundmoney=102000000,
blockrecord01[10] = 0,
blockrecord02[10] = 0;



DIFF := EMA(CLOSE,12) - EMA(CLOSE,26);
DEA  := EMA(DIFF,9);
MACD1 := 2*(DIFF-DEA), COLORSTICK;

 /////////////////////////////////////////
adjustmentRatiobuy ：= 0.5；////////////////每天买入比例
adjustmentRatioshell：= 0.5；   /////////////////每天卖出比例

//计算单股条件
x:=stkindi($zzz, '组合模型单股示范a.x1', 0, 6, 0, 4);

m1:=ma(c,5);
m2:=ma(c,10);
m3:=ma(c,20);
m4:=ma(c,30);
m5:=ma(c,60);
m6:=ma(c,120);
m7:=ma(c,240);


hs300cc:=callstock('sh000300',vtclose,-1,0);
//hs300cc:=STKINDI('sh000300','300定义收盘.300定义收盘',0,5,0);



////////////////////////////////

//////根据指数控制每天开仓的比例

//////////////////////////////



if c<m1 and m1<ref(m1,1) and m1<m5 then begin
 adjustmentRatiobuy :=0,linethick0 ; 
   //  也可以设置为0
end

if c>ma(c,3) and diff>0  and macd1>0  then begin
  adjustmentRatioshell :=0.15;   //  也可以设置为0
end



maxAdjustbuy := round(adjustmentRatiobuy * maxHolding+0.49),noaxis;
maxAdjustshell := round(adjustmentRatioshell * maxHolding+0.49),noaxis;



bbbbb:=adjustmentRatiobuy,noaxis;
sssss:=adjustmentRatioshell,noaxis;


//指数当前价格对冲标的
hs300c := callstock('sh000300', vtclose,-1, 0);
//hs300c := callstock('sz399316', vtclose, 6, 0);

//计算拥有买点卖点的股票候选队列
buymmm[10] := 0;
sellmmm[10] := 0;
shizhi := 0;
duichong := 0;
totalweight := 0;
x := 1;


tingpai:=0;
tingpaiweight:=0;
//

for stock in $zzz do
begin
    stockInfo := getStockInfo(stock, 0);
    inHolding := isstockinholding(stock);   
    lRise := 1;
    if exist(lastPrice, stock) then
        lRise := stockInfo.price/lastPrice[stock];
  
    
    //统计上周期到这周期的收益
    if inHolding then
    begin
        weight := 1;
        rise := stockInfo.price/ lastPrice[stock] * weight;
        if rise = 0 then
			rise := 1;
        futurerise := hs300c / lasthsprice * weight;
        if isvalid(rise) then
        begin
            shizhi := shizhi + rise;
            duichong := duichong + (rise - futurerise);
            totalweight := totalweight + weight;
        end
    end
    x := stockInfo.price;

    if stockInfo.price <> 0 then
    begin
        lastPrice[stock] := stockInfo.price;
    end
////计算提牌比例2----计算持仓中的停牌股/////
 if inHolding  and stockInfo.suspend = 1    then begin
    stockweight := getweight(stock);
    tingpaiweight:=tingpaiweight+stockweight;
    tingpai:=tingpai+1;
 end
  
    //单股中已经没有持仓，但组合中有持仓，则放入卖出备选and  lRise < 1.09
    if stockInfo.holding = 0 and inHolding and  lRise < 1.095 and stockInfo.suspend = 0 then 
    begin
        groupPossibleSell(stock);//放入卖出备选
        rankSell1 := 1;//extdatarank('z022x', 0, stock);//卖出选股因子1cje118ref3
       // rankSell2 := extdatarank('zf', 0, stock);//卖出选股因子2
       // sellRank := rankSell1 * 0.8 +rankSell2 * 0.2;//两个选股因子的权重叠加，得出最终的权重，此处可扩展为多个选股因子
        sellRank :=rankSell1;
//        for i in sellmmm do //
//        begin//
//            if i = sellRank then//
//            begin//
//                sellRank := sellRank + rankAdjust;//
//            end //
//        end//
		while exist(sellmmm, sellRank) do
			sellRank := sellRank + rankAdjust; 
        sellmmm[sellRank] := stock;
       sss[sellRank] := stock;//根据最终的权重排序

   end

    //非持仓个股出现买点
    if stockInfo.holding = 1 and not(inHolding) and lRise > 0.905 and lRise < 1.095 and stockInfo.suspend = 0  and stockinfo.buy=1  then  
    begin
        groupPossibleBuy(stock);
         rank1 :=1;//extdatarank('vol1', 0, stock);//选股因子1cje117ref2
      //  rank2 := extdatarank('zf', 0, stock);//选股因子2
      //  finalRank := rank1 * 0.7 + rank2 * 0.3;//两个选股因子的权重叠加，得出最终的权重，此处可扩展为多个选股因子
       finalRank := rank1;
//        for i in buymmm do 
//        begin
//            if i = finalRank then
//            begin
//                finalRank := finalRank + rankAdjust;
//            end 
//        end 
		while exist(buymmm, finalRank) do
			finalRank := finalRank + rankAdjust;
        buymmm[finalRank] := stock;

           ttt[finalRank] := stock;//根据最终的权重排序

    end

    //处理持仓停盘股票，有效日期可以自己设定
    if date()=20141023 and inholding and stockInfo.suspend = 1 then 
    begin
        groupSell(stock);
        currHolding := currHolding - 1;
    end

end
lasthsprice := hs300c;

//卖出，不超过最大卖出比率
adjustSellNum := 0;
minhold:=if (diff>0 and c>ma(c,60)  ,maxHolding*0.5,0 );////



for item in sss do
begin
    if adjustSellNum < maxAdjustshell    and currHolding + minhold>0 and isStockInHolding(sss[item]) then
    begin
        stockcode := sss[item];
        succ := groupsell(stockcode);
        if succ then
        begin
            adjustSellNum := adjustSellNum + 1;
            currHolding := currHolding - 1;
        end
    end        
end

//买入，不超过最大买入比率
adjustBuyNum := 0;
maxhold:=if(macd1<0 and diff<0 and macd1<ref(macd1,1),maxHolding*0.7,0

);

for item in ttt do
begin
    if currHolding +maxhold< maxHolding  and adjustBuyNum < maxAdjustbuy then
    begin
        stockInfo := getStockInfo(ttt[item], 0);
        currHolding := currHolding + 1;
        groupBuy(ttt[item]);
        adjustBuyNum := adjustBuyNum + 1;
    end
end

zhangfu := 0;
if fullholding = 1 then
    zhangfu := shizhi / totalweight;
else
    zhangfu := (shizhi + maxholding - totalweight) / maxholding;
if isvalid(zhangfu) and zhangfu <>0 then
begin
    profit1 := profit1 * zhangfu;
    profit2 := profit2 + zhangfu-1;
end

duichongzhangfu := 0;
if fullholding = 1 then
    duichongzhangfu := duichong / totalweight;
else
    duichongzhangfu := duichong / maxholding;
if isvalid(duichongzhangfu) then
begin
    hs3001 := hs3001 * (1 + duichongzhangfu);
    hs3002 := hs3002 + duichongzhangfu;
end
bb:=adjustBuyNum,nodraw;
ss:=adjustSellNum,nodraw;
lhsall:=sum((bb+ss)/maxHolding,0),nodraw;
复利收益 := profit1,noaxis;
单利收益 :profit2-lhsall*0.002,noaxis;
对冲单利 :hs3002-lhsall*0.002,noaxis;
对冲复利 :=hs3001;
xx := zhangfu, nodraw;
xx1 := lasthsprice, nodraw;
xx2 := duichong, nodraw;

//计算最大回撤//
huiche1:=(hhv(profit2,0)-profit2)/hhv(profit2,0);
if profit2>maxhuiche1 then begin
maxhuiche1:=huiche1;
end
//最大回撤单利:maxhuiche1;

huiche2:=(hhv(profit2,0)-profit2);
if huiche2>maxhuiche2 then begin
maxhuiche2:=huiche2;
end
最大回撤单利:maxhuiche2;
最近回撤：huiche2，noaxis；
持仓量：currHolding, noaxis;
持仓比:currHolding/maxHolding,waibushuju,nodraw;
///////计算停牌比例3---最后计算///////
停牌股票数量比例:=tingpai/maxHolding,nodraw;
//停牌股票权重比例:tingpaiweight/currWeightSum;



M:=BARSLAST(year<>REF(year,1))+1,noaxis;

年换手:sum((bb+ss)/maxHolding,m),nodraw;


年华单利收益:单利收益-ref（单利收益，m）,nodraw;
