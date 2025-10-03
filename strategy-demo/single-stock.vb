VARIABLE:cj1=0,hszhishu:=0,BBD=0,zhishu=0,tmp=0,tmpshort=0,buypoint=0,sellpoint=0,profit=0,TestHolding=0,maxzhishu=0,huiche=0,maxhuiche=0,DCS=0,maxprofit=0,maxDhuiche=0,Dhuiche=0,maxshortprofit=0, hs300bp=0,hstmp=0,TMPzhishu=0,hs300bp=0;

//……………………下单参数定义……………………………………

//ORDERTYPE:=1101;//…………下单类型
//ACCOUNTID:='580000';//…………填写对应下单账号
//ORDERCODE:=STKLABEL();//…………下单代码
//PRICETYPE:=5;//…………下单价格类型
//VOLUME:=100;//…………下单数量（金额）

//…………………………………………………………………………

DIFF := EMA(CLOSE,12) - EMA(CLOSE,26);
DEA  := EMA(DIFF,9);
MACD1 := 2*(DIFF-DEA), COLORSTICK;
hs300c:=callstock('sh000300',vtclose,-1,0);/////引用其他证券价格
/////////////////////均线
m1:=ma(c,5);
m2:=ma(c,10);
m3:=ma(c,20);
m4:=ma(c,30);
m5:=ma(c,60);
m6:=ma(c,120);
m7:=ma(c,240);



///////////////////////////////////////////////////

M:=BARSLAST(date<>REF(date,1))+1;//////当天开盘的k线数
/////////////////////////////////////////////



t:BARSLAST(TestHolding=0),nodraw;//////////持仓周期

zst:=(hs300c-ref(hs300c,t))/ref(hs300c,t);//////持仓期间指数涨跌幅

ggt:=(c-ref(c,t))/ref(c,t);///////////

CJt:= 1*(GGt) ,NOAXIS;////////计算纯多头实时收益

dcCJt:= 1*(GGt-zst) ,NOAXIS;////////计算对冲实时收益
//

cjt1:=if(TestHolding>0,(cjt-ref(cjt,1))*100，0）,LINETHICK0;////每个周期的多头收益
dccjt1:=if(TestHolding>0,(dccjt-ref(dccjt,1))*100，0）,LINETHICK0；//每个周期的对冲收益


qzzhishu:=1*sum(cjt1,0),NOAXIS;//计算实时收益的净值

qzdczhishu:=1*sum(dccjt1,0),NOAXIS;//计算实时对冲收益的净值

bk:= c>= hhv(c,20) and c>m5;//////////开仓条件

bp:=(t>=3 and  m1<m3 and c<o and c<m1)////平仓条件

；
//

nn:=0;//////往后推迟几个周期交易//

IF (ref(Bk,nn) and not(bp) and  TestHolding=0  ） THEN BEGIN
	TestHolding:=1;	
	BBD:=BARPOS;
   DRAWTEXT(1 ,H+4,'买入');
   VERTLINE(1 ,h+10,l-10,coloryellow,1,VTDOT);
	//P:=PASSORDER(23,ORDERTYPE,ACCOUNTID,ORDERCODE,PRICETYPE,-1,VOLUME{下单量});
   hs300bp:=callstock('sh000300',vtclose,-1,0); 
	buypoint:=close;	
	tmp:=zhishu;
	hstmp:=hszhishu;
END	
//卖出
IF (ref(bp,nn) AND TestHolding>0   ) THEN BEGIN
    TestHolding:=0;
    BBD:=0;
    DRAWTEXT(1,H+1,'卖出');
    VERTLINE(1,h+10,l-10,colorwhite,1,VTDOT);
	//P:=PASSORDER(23,ORDERTYPE,ACCOUNTID,ORDERCODE,PRICETYPE,-1,VOLUME{下单量});
    hs300sp:=callstock('sh000300',vtclose,-1,0);    
    thisprofit:=(close-buypoint)/buypoint;
 	HSthisprofit:=(hs300sp-hs300bp)/hs300bp;
    HSzhishu:=(hstmp+hsthisprofit);
    zhishu:=(tmp+thisprofit-0.003);
    buypoint:=0;
    hs300bp:=0;
    profit:=profit+thisprofit;
    DCS:=DCS+1;
END

//…………………回撤统计开始…………………………………	
if profit>maxprofit THEN BEGIN 	
	maxprofit:=profit; 	
	Dhuiche:=0; 	
END 

IF profit<maxprofit THEN BEGIN    
	Dhuiche:=maxprofit-profit;    
END 

IF Dhuiche>maxDhuiche THEN BEGIN     
	maxDhuiche:=Dhuiche;     
END 

if profit>maxprofit THEN BEGIN 	
	maxprofit:=profit; 	
	Dhuiche:=0; 	
END 

IF profit<maxprofit THEN BEGIN    
	Dhuiche:=maxprofit-profit;    
END 

IF Dhuiche>maxDhuiche THEN BEGIN     
	maxDhuiche:=Dhuiche;     
END 
//……………………回撤统计结束………………………………

BYL:=IF(buypoint>0,close-buypoint,0);
vv:=hs300bp;
指数:zhishu,NOAXIS,coloryellow;
对应指数:=hszhishu,NOAXIS,colorwhite;
对冲:=指数-对应指数,NOAXIS,colorblue;
dczs:=TMPzhishu,NOAXIS,colorblue;
最近浮盈:=thisprofit,LINETHICK0;
最近指数涨跌:=HSthisprofit,LINETHICK0;
最近对冲收益:=thisprofit-HSthisprofit,LINETHICK0;

交易次数:DCS,LINETHICK0;

最近回撤:=hhv(指数,0)-指数,noaxis;
最大回撤率db：hhv(（hhv(指数,0)-指数）,0),LINETHICK0;
持仓时间：=count(TestHolding>0,0),LINETHICK0;
交易时间：=count(hs300c>0,0),LINETHICK0;
ttttt:TestHolding,LINETHICK0;
平均单边:指数/交易次数,LINETHICK0;
平均对冲:=对冲/交易次数,LINETHICK0;
最大回撤率dc：=hhv(（hhv(对冲,0)-对冲）,0),LINETHICK0;
xpdymd指数:zhishu,NOAXIS,coloryellow;
胜率：count(指数>ref(指数,1),0)/DCS,LINETHICK0;